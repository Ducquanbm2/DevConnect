"""Performance benchmark for NFR-01 (Q07): >= 1,000 articles, 20 concurrent users."""

from __future__ import annotations

import json
import os
import random
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import httpx

BASE_URL = os.environ.get("DEVCONNECT_BASE_URL", "http://localhost:8080/api/v1")
EVIDENCE_DIR = Path(__file__).resolve().parent.parent / "tasks" / "pa04-evidence" / "t16"
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)


def run_backend_python(code: str) -> str:
    return subprocess.check_output(
        ["docker", "compose", "exec", "-T", "backend", "python", "-c", code],
        text=True,
        encoding="utf-8",
    ).strip()


def seed_1000_load_articles() -> list[str]:
    script = """
from datetime import UTC, datetime, timedelta
from sqlalchemy import select
from app.db.session import SessionLocal
from app.models import Article, ArticleTag, Tag, User

with SessionLocal() as db:
    author = db.execute(select(User).where(User.username == 'usera')).scalar_one()
    tag = db.execute(select(Tag).where(Tag.slug == 'fastapi')).scalar_one()
    existing = db.execute(select(Article.slug).where(Article.slug.like('perf-load-%'))).scalars().all()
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
                # 1. List
                t0 = time.perf_counter()
                r1 = client.get(f"/articles?page={rng.randint(1, 10)}&page_size=10")
                timings["list"].append(time.perf_counter() - t0)
                if r1.status_code != 200:
                    errors["list"] += 1

                # 2. Detail
                slug = rng.choice(sample_slugs)
                t0 = time.perf_counter()
                r2 = client.get(f"/articles/{slug}")
                timings["detail"].append(time.perf_counter() - t0)
                if r2.status_code != 200:
                    errors["detail"] += 1

                # 3. Search + Tag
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
        summary[flow] = {
            "requests": len(vals),
            "errors": errors[flow],
            "p50_ms": round(statistics.median(vals_sorted) * 1000, 2),
            "p95_ms": round(vals_sorted[p95_idx] * 1000, 2),
            "max_ms": round(vals_sorted[-1] * 1000, 2),
            "within_2s_pct": round(within_2s * 100.0 / len(vals), 2),
        }

    overall_within_2s = round(
        sum(1 for v in all_latencies if v <= 2.0) * 100.0 / len(all_latencies), 2
    )
    passed = overall_within_2s >= 95.0 and sum(errors.values()) == 0

    report = {
        "executed_at": datetime.now(UTC).isoformat(),
        "concurrent_users": 20,
        "public_articles_count": int(total_pub),
        "total_requests": len(all_latencies),
        "overall_within_2s_pct": overall_within_2s,
        "threshold_pct": 95.0,
        "passed": passed,
        "flows": summary,
    }
    out_path = EVIDENCE_DIR / "perf-results.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
