"""Performance benchmark for NFR-01 (Q07): >= 1,000 articles, 20 concurrent users."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import random
import statistics
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import httpx

ROOT_DIR = Path(__file__).resolve().parent.parent
BASE_URL = os.environ.get("DEVCONNECT_BASE_URL", "http://localhost:8080/api/v1")
EVIDENCE_DIR = ROOT_DIR / "tasks" / "pa04-evidence" / "t16"
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)


def run_backend_python(code: str) -> str:
    return subprocess.check_output(
        ["docker", "compose", "exec", "-T", "backend", "python", "-c", code],
        text=True,
        encoding="utf-8",
        cwd=ROOT_DIR,
    ).strip()


def get_machine_specs() -> dict:
    cpu_model = "unknown"
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass

    ram_gb = None
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                kb = int(line.split()[1])
                ram_gb = round(kb / (1024 * 1024), 2)
                break
    except OSError:
        pass

    docker_ver = subprocess.check_output(["docker", "--version"], text=True, cwd=ROOT_DIR).strip()
    return {
        "os": f"{platform.system()} {platform.release()}",
        "machine": platform.machine(),
        "cpu_model": cpu_model,
        "cpu_cores": os.cpu_count(),
        "ram_gb": ram_gb,
        "docker": docker_ver,
    }


def seed_1000_load_articles() -> list[str]:
    script = """
from datetime import UTC, datetime, timedelta
from sqlalchemy import select
from app.db.session import SessionLocal
from app.models import Article, ArticleTag, Tag, User

with SessionLocal() as db:
    author = db.execute(select(User).where(User.username == 'usera')).scalar_one()
    tag = db.execute(select(Tag).where(Tag.slug == 'fastapi')).scalar_one()
    existing = set(db.execute(select(Article.slug).where(Article.slug.like('perf-load-%'))).scalars().all())
    if len(existing) < 1000:
        now = datetime.now(UTC)
        to_add = []
        for i in range(1000):
            slug = f'perf-load-{i:04d}'
            if slug in existing:
                continue
            art = Article(
                author_id=author.id,
                title=f'Load Test FastAPI Article #{i:04d}',
                slug=slug,
                summary=f'Performance summary #{i:04d}',
                content_markdown=f'# Load Article {i}\\n\\nBenchmark payload for NFR-01.',
                status='PUBLISHED',
                is_hidden=False,
                published_at=now - timedelta(minutes=i),
            )
            db.add(art)
            to_add.append(art)
        db.flush()
        for art in to_add:
            db.add(ArticleTag(article_id=art.id, tag_id=tag.id))
        db.commit()
    slugs = db.execute(select(Article.slug).where(Article.slug.like('perf-load-%')).limit(50)).scalars().all()
    print(','.join(slugs))
"""
    raw = run_backend_python(script)
    return [s for s in raw.split(",") if s]


def cleanup_load_articles() -> None:
    script = """
from sqlalchemy import delete
from app.db.session import SessionLocal
from app.models import Article

with SessionLocal() as db:
    db.execute(delete(Article).where(Article.slug.like('perf-load-%')))
    db.commit()
"""
    run_backend_python(script)


def main() -> int:
    commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True, cwd=ROOT_DIR).strip()
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True, cwd=ROOT_DIR).strip())
    diff_raw = subprocess.check_output(
        ["git", "diff", "HEAD", "--", "backend", "frontend", "nginx", "scripts", ".env.example", ".nvmrc", ".github", "docker-compose.yml"],
        cwd=ROOT_DIR,
    )
    diff_sha = hashlib.sha256(diff_raw).hexdigest()[:12] if diff_raw else "clean"
    alembic_cur = subprocess.check_output(
        ["docker", "compose", "exec", "-T", "backend", "alembic", "current"],
        text=True,
        cwd=ROOT_DIR,
    ).strip()

    print("Seeding >= 1,000 published articles for NFR-01 benchmark...")
    sample_slugs = seed_1000_load_articles()
    assert len(sample_slugs) >= 20, "Failed to seed load test articles"

    total_pub = run_backend_python(
        "from sqlalchemy import func, select; from app.db.session import SessionLocal; from app.models import Article; "
        "db=SessionLocal(); print(db.execute(select(func.count()).select_from(Article).where(Article.status=='PUBLISHED', Article.is_hidden.is_(False), Article.deleted_at.is_(None))).scalar_one())"
    )
    print(f"Total public published articles during benchmark: {total_pub}")

    timings: dict[str, list[float]] = {"list": [], "detail": [], "search": []}
    errors: dict[str, int] = {"list": 0, "detail": 0, "search": 0}

    def worker(worker_id: int) -> None:
        rng = random.Random(worker_id + 42)
        with httpx.Client(base_url=BASE_URL, timeout=10.0) as client:
            for _ in range(10):
                t0 = time.perf_counter()
                r1 = client.get(f"/articles?page={rng.randint(1, 10)}&page_size=10")
                timings["list"].append(time.perf_counter() - t0)
                if r1.status_code != 200:
                    errors["list"] += 1

                slug = rng.choice(sample_slugs)
                t0 = time.perf_counter()
                r2 = client.get(f"/articles/{slug}")
                timings["detail"].append(time.perf_counter() - t0)
                if r2.status_code != 200:
                    errors["detail"] += 1

                t0 = time.perf_counter()
                r3 = client.get("/articles?q=FastAPI&tag=fastapi&page=1&page_size=10")
                timings["search"].append(time.perf_counter() - t0)
                if r3.status_code != 200:
                    errors["search"] += 1

    try:
        with ThreadPoolExecutor(max_workers=20) as pool:
            list(pool.map(worker, range(20)))
    finally:
        cleanup_load_articles()

    summary: dict[str, dict] = {}
    all_latencies: list[float] = []
    for flow, vals in timings.items():
        all_latencies.extend(vals)
        vals_sorted = sorted(vals)
        within_2s = sum(1 for v in vals if v <= 2.0)
        p95_idx = max(0, int(0.95 * len(vals_sorted)) - 1)
        req_count = len(vals)
        err_count = errors[flow]
        summary[flow] = {
            "requests": req_count,
            "errors": err_count,
            "error_rate_pct": round(err_count * 100.0 / req_count, 2) if req_count else 0.0,
            "p50_ms": round(statistics.median(vals_sorted) * 1000, 2),
            "p95_ms": round(vals_sorted[p95_idx] * 1000, 2),
            "max_ms": round(vals_sorted[-1] * 1000, 2),
            "within_2s_pct": round(within_2s * 100.0 / req_count, 2),
        }

    total_reqs = len(all_latencies)
    total_errs = sum(errors.values())
    overall_within_2s = round(
        sum(1 for v in all_latencies if v <= 2.0) * 100.0 / total_reqs, 2
    )
    overall_err_rate = round(total_errs * 100.0 / total_reqs, 2) if total_reqs else 0.0
    passed = overall_within_2s >= 95.0 and total_errs == 0 and int(total_pub) >= 1000

    report = {
        "run_id": f"t16-perf-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}",
        "commit": commit,
        "git_dirty": dirty,
        "code_diff_sha256": diff_sha,
        "executed_at": datetime.now(UTC).isoformat(),
        "base_url": BASE_URL,
        "migration_revision": alembic_cur,
        "machine_specs": get_machine_specs(),
        "concurrent_users": 20,
        "public_articles_count": int(total_pub),
        "total_requests": total_reqs,
        "total_errors": total_errs,
        "overall_error_rate_pct": overall_err_rate,
        "overall_within_2s_pct": overall_within_2s,
        "threshold_pct": 95.0,
        "result": "Đạt" if passed else "Không đạt",
        "passed": passed,
        "flows": summary,
    }
    out_path = EVIDENCE_DIR / "perf-results.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
