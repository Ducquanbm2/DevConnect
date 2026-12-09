"""Operations & Backup/Restore verification runner for PA04 (T16: Q04, Q05, Q06, Q08)."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path

import httpx
from PIL import Image

BASE_URL = os.environ.get("DEVCONNECT_BASE_URL", "http://localhost:8080/api/v1")
FRONTEND_HEALTH_URL = "http://localhost:8080/api/health"
EVIDENCE_DIR = Path(__file__).resolve().parent.parent / "tasks" / "pa04-evidence" / "t16"
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)


def run_cmd(cmd: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, text=True, encoding="utf-8", capture_output=True, check=check)


def make_png(color: tuple[int, int, int]) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (48, 48), color=color).save(buf, format="PNG")
    return buf.getvalue()


def wait_healthy(url: str, timeout: int = 60) -> httpx.Response:
    deadline = time.time() + timeout
    last_err = None
    while time.time() < deadline:
        try:
            r = httpx.get(url, timeout=3.0)
            if r.status_code == 200:
                return r
        except Exception as exc:
            last_err = exc
        time.sleep(1.5)
    raise RuntimeError(f"Service at {url} did not become healthy within {timeout}s ({last_err})")


def main() -> int:
    results: list[dict] = []
    commit = run_cmd(["git", "rev-parse", "--short", "HEAD"]).stdout.strip()

    # Login User A & Admin
    with httpx.Client(base_url=BASE_URL, timeout=15.0) as client:
        tok_a = client.post(
            "/auth/login", json={"email": "usera@devconnect.vn", "password": "Password123!"}
        ).json()["data"]["access_token"]
        tok_b = client.post(
            "/auth/login", json={"email": "userb@devconnect.vn", "password": "Password123!"}
        ).json()["data"]["access_token"]
        tok_adm = client.post(
            "/auth/login", json={"email": "admin@devconnect.vn", "password": "AdminPass123!"}
        ).json()["data"]["access_token"]

        # Create persistent test assets for Q04 & Q06
        pub_png = make_png((11, 138, 203))
        pub_sha = hashlib.sha256(pub_png).hexdigest()
        up_pub = client.post(
            "/uploads/images",
            headers={"Authorization": f"Bearer {tok_a}"},
            files={"file": ("q06_pub.png", pub_png, "image/png")},
        ).json()["data"]
        pub_art = client.post(
            "/articles",
            headers={"Authorization": f"Bearer {tok_a}"},
            json={
                "title": "Q04 Q06 Persistent Public Article",
                "content_markdown": f"Persistent image ![pub]({up_pub['url']})",
                "status": "PUBLISHED",
                "tag_ids": [],
            },
        ).json()["data"]

        draft_png = make_png((180, 40, 60))
        draft_sha = hashlib.sha256(draft_png).hexdigest()
        up_draft = client.post(
            "/uploads/images",
            headers={"Authorization": f"Bearer {tok_a}"},
            files={"file": ("q06_draft.png", draft_png, "image/png")},
        ).json()["data"]
        draft_art = client.post(
            "/articles",
            headers={"Authorization": f"Bearer {tok_a}"},
            json={
                "title": "Q06 Private Draft Article",
                "content_markdown": f"Draft image ![draft]({up_draft['url']})",
                "status": "DRAFT",
                "tag_ids": [],
            },
        ).json()["data"]

        # Q04: Health 200/503 + Compose restart persistence
        r_be_200 = client.get("/health")
        r_fe_200 = httpx.get(FRONTEND_HEALTH_URL, timeout=5.0)

        run_cmd(["docker", "compose", "stop", "db"])
        time.sleep(1.5)
        r_be_503 = client.get("/health")
        body_503 = r_be_503.text
        no_secret_leak = (
            "devconnect_secret" not in body_503
            and "postgresql" not in body_503.lower()
            and "5432" not in body_503
        )

        run_cmd(["docker", "compose", "start", "db"])
        # Wait db healthy then restart backend & nginx to verify persistence across restarts
        for _ in range(30):
            ps_out = run_cmd(["docker", "compose", "ps", "db"]).stdout
            if "healthy" in ps_out:
                break
            time.sleep(1.0)
        run_cmd(["docker", "compose", "restart", "backend", "nginx"])
        r_be_after = wait_healthy(f"{BASE_URL}/health", timeout=60)
        wait_healthy(FRONTEND_HEALTH_URL, timeout=60)

        r_persisted_art = client.get(f"/articles/{pub_art['slug']}")
        r_persisted_img = client.get(up_pub["url"].removeprefix("/api/v1"))
        q04_ok = (
            r_be_200.status_code == 200
            and r_fe_200.status_code == 200
            and r_be_503.status_code == 503
            and r_be_503.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
            and no_secret_leak
            and r_be_after.status_code == 200
            and r_persisted_art.status_code == 200
            and r_persisted_img.status_code == 200
            and hashlib.sha256(r_persisted_img.content).hexdigest() == pub_sha
        )
        results.append(
            {
                "id": "Q04",
                "result": "Đạt" if q04_ok else "Không đạt",
                "executed_at": datetime.now(UTC).isoformat(),
                "commit": commit,
                "details": {
                    "be_health_200": r_be_200.status_code,
                    "fe_health_200": r_fe_200.status_code,
                    "be_health_when_db_down": r_be_503.status_code,
                    "no_db_secret_leak": no_secret_leak,
                    "persisted_article_after_restart": r_persisted_art.status_code,
                    "persisted_image_sha256_match": (
                        hashlib.sha256(r_persisted_img.content).hexdigest() == pub_sha
                    ),
                },
            }
        )
        print(f"[Q04] {'PASS' if q04_ok else 'FAIL'}")

        # Trigger a moderation action for Q05 audit log check, then revert
        mod_hide = client.patch(
            f"/admin/articles/{pub_art['id']}/moderation",
            headers={"Authorization": f"Bearer {tok_adm}"},
            json={
                "action": "hide",
                "reason": "Q05 audit log test",
                "expected_updated_at": pub_art["updated_at"],
            },
        )
        assert mod_hide.status_code == 200
        mod_unhide = client.patch(
            f"/admin/articles/{pub_art['id']}/moderation",
            headers={"Authorization": f"Bearer {tok_adm}"},
            json={
                "action": "unhide",
                "reason": "Q05 audit log restore",
                "expected_updated_at": mod_hide.json()["data"]["updated_at"],
            },
        )
        assert mod_unhide.status_code == 200

        # Q05: Access & moderation logs with request_id, no password/token leak
        logs_raw = run_cmd(["docker", "compose", "logs", "backend", "--tail", "250"]).stdout
        access_samples = []
        audit_samples = []
        for line in logs_raw.splitlines():
            idx = line.find("{")
            if idx == -1:
                continue
            try:
                obj = json.loads(line[idx:])
            except json.JSONDecodeError:
                continue
            if obj.get("event") == "http_access" and len(access_samples) < 5:
                access_samples.append(obj)
            elif obj.get("event") == "moderation_audit":
                audit_samples.append(obj)

        sensitive_absent = all(
            s not in logs_raw
            for s in ("Password123!", "AdminPass123!", "$argon2", "Bearer eyJ")
        )
        q05_ok = (
            len(access_samples) >= 1
            and all(
                all(k in s for k in ("timestamp", "request_id", "method", "path", "status_code", "duration_ms"))
                for s in access_samples
            )
            and len(audit_samples) >= 1
            and all(
                all(k in s for k in ("request_id", "actor_id", "target_article_id", "action", "result"))
                for s in audit_samples
            )
            and sensitive_absent
        )
        (EVIDENCE_DIR / "sample-logs.json").write_text(
            json.dumps(
                {
                    "access_samples": access_samples,
                    "audit_samples": audit_samples[-2:],
                    "sensitive_absent": sensitive_absent,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        results.append(
            {
                "id": "Q05",
                "result": "Đạt" if q05_ok else "Không đạt",
                "executed_at": datetime.now(UTC).isoformat(),
                "commit": commit,
                "details": {
                    "access_log_count": len(access_samples),
                    "moderation_audit_count": len(audit_samples),
                    "sensitive_absent": sensitive_absent,
                },
            }
        )
        print(f"[Q05] {'PASS' if q05_ok else 'FAIL'}")

        # Q06: Real backup PostgreSQL + /uploads -> restore into isolated DB + dir & verify ACL
        backup_tmp = EVIDENCE_DIR / "tmp_backup_q06"
        backup_tmp.mkdir(parents=True, exist_ok=True)
        dump_file = backup_tmp / "db.dump"
        uploads_tar = backup_tmp / "uploads.tar.gz"

        dump_proc = subprocess.run(
            ["docker", "compose", "exec", "-T", "db", "pg_dump", "-U", "devconnect", "-d", "devconnect_db", "-Fc"],
            capture_output=True,
            check=True,
        )
        dump_file.write_bytes(dump_proc.stdout)

        tar_proc = subprocess.run(
            ["docker", "compose", "exec", "-T", "backend", "tar", "-czf", "-", "-C", "/app", "uploads"],
            capture_output=True,
            check=True,
        )
        uploads_tar.write_bytes(tar_proc.stdout)

        # Restore into isolated database devconnect_restore_test and /tmp/q06_restore
        run_cmd(["docker", "compose", "exec", "-T", "db", "psql", "-U", "devconnect", "-d", "postgres", "-c", "DROP DATABASE IF EXISTS devconnect_restore_test;"])
        run_cmd(["docker", "compose", "exec", "-T", "db", "psql", "-U", "devconnect", "-d", "postgres", "-c", "CREATE DATABASE devconnect_restore_test;"])
        subprocess.run(
            ["docker", "compose", "exec", "-T", "db", "pg_restore", "-U", "devconnect", "-d", "devconnect_restore_test", "--no-owner"],
            input=dump_file.read_bytes(),
            capture_output=True,
            check=True,
        )
        run_cmd(["docker", "compose", "exec", "-T", "backend", "sh", "-c", "rm -rf /tmp/q06_restore && mkdir -p /tmp/q06_restore"])
        subprocess.run(
            ["docker", "compose", "exec", "-T", "backend", "tar", "-xzf", "-", "-C", "/tmp/q06_restore"],
            input=uploads_tar.read_bytes(),
            capture_output=True,
            check=True,
        )

        verify_py = f"""
import hashlib, json
from fastapi.testclient import TestClient
from app.core.config import settings
from app.main import app

settings.UPLOAD_DIR = "/tmp/q06_restore/uploads"
with TestClient(app) as c:
    pub_art = c.get("/api/v1/articles/{pub_art['slug']}").status_code
    pub_img = c.get("{up_pub['url']}")
    pub_sha_ok = pub_img.status_code == 200 and hashlib.sha256(pub_img.content).hexdigest() == "{pub_sha}"
    draft_owner = c.get("/api/v1/articles/{draft_art['slug']}", headers={{"Authorization": "Bearer {tok_a}"}}).status_code
    draft_img_owner = c.get("{up_draft['url']}", headers={{"Authorization": "Bearer {tok_a}"}})
    draft_sha_ok = draft_img_owner.status_code == 200 and hashlib.sha256(draft_img_owner.content).hexdigest() == "{draft_sha}"
    draft_guest = c.get("/api/v1/articles/{draft_art['slug']}").status_code
    draft_img_guest = c.get("{up_draft['url']}").status_code
    draft_b = c.get("/api/v1/articles/{draft_art['slug']}", headers={{"Authorization": "Bearer {tok_b}"}}).status_code
    draft_adm = c.get("/api/v1/articles/{draft_art['slug']}", headers={{"Authorization": "Bearer {tok_adm}"}}).status_code
    draft_img_adm = c.get("{up_draft['url']}", headers={{"Authorization": "Bearer {tok_adm}"}}).status_code
    print(json.dumps({{
        "pub_art": pub_art,
        "pub_sha_ok": pub_sha_ok,
        "draft_owner": draft_owner,
        "draft_sha_ok": draft_sha_ok,
        "draft_guest": draft_guest,
        "draft_img_guest": draft_img_guest,
        "draft_b": draft_b,
        "draft_adm": draft_adm,
        "draft_img_adm": draft_img_adm,
    }}))
"""
        restore_check_raw = run_cmd(
            [
                "docker",
                "compose",
                "exec",
                "-T",
                "-e",
                "DATABASE_URL=postgresql+psycopg://devconnect:devconnect_secret@db:5432/devconnect_restore_test",
                "backend",
                "python",
                "-c",
                verify_py,
            ]
        ).stdout.strip().splitlines()[-1]
        restore_metrics = json.loads(restore_check_raw)

        # Cleanup temporary restore artifacts & Q04/Q06 test articles
        run_cmd(["docker", "compose", "exec", "-T", "db", "psql", "-U", "devconnect", "-d", "postgres", "-c", "DROP DATABASE IF EXISTS devconnect_restore_test;"])
        run_cmd(["docker", "compose", "exec", "-T", "backend", "rm", "-rf", "/tmp/q06_restore"])
        shutil.rmtree(backup_tmp, ignore_errors=True)
        client.delete(f"/articles/{pub_art['id']}?confirm=true", headers={"Authorization": f"Bearer {tok_a}"})
        client.delete(f"/articles/{draft_art['id']}?confirm=true", headers={"Authorization": f"Bearer {tok_a}"})

        q06_ok = (
            restore_metrics["pub_art"] == 200
            and restore_metrics["pub_sha_ok"] is True
            and restore_metrics["draft_owner"] == 200
            and restore_metrics["draft_sha_ok"] is True
            and restore_metrics["draft_guest"] == 404
            and restore_metrics["draft_img_guest"] == 404
            and restore_metrics["draft_b"] == 404
            and restore_metrics["draft_adm"] == 404
            and restore_metrics["draft_img_adm"] == 404
        )
        results.append(
            {
                "id": "Q06",
                "result": "Đạt" if q06_ok else "Không đạt",
                "executed_at": datetime.now(UTC).isoformat(),
                "commit": commit,
                "details": {
                    "dump_bytes": len(dump_proc.stdout),
                    "uploads_tar_bytes": len(tar_proc.stdout),
                    **restore_metrics,
                },
            }
        )
        print(f"[Q06] {'PASS' if q06_ok else 'FAIL'}")

    # Q08: Architecture, Alembic, Ruff, Pytest on PostgreSQL 15
    alembic_cur = run_cmd(["docker", "compose", "exec", "-T", "backend", "alembic", "current"]).stdout.strip()
    ruff_proc = run_cmd(["docker", "compose", "exec", "-T", "backend", "ruff", "check", "."], check=False)
    run_cmd(["docker", "compose", "exec", "-T", "db", "psql", "-U", "devconnect", "-d", "postgres", "-c", "DROP DATABASE IF EXISTS devconnect_test;"])
    run_cmd(["docker", "compose", "exec", "-T", "db", "psql", "-U", "devconnect", "-d", "postgres", "-c", "CREATE DATABASE devconnect_test;"])
    pytest_proc = run_cmd(
        [
            "docker",
            "compose",
            "exec",
            "-T",
            "-e",
            "ENVIRONMENT=test",
            "-e",
            "DATABASE_URL=postgresql+psycopg://devconnect:devconnect_secret@db:5432/devconnect_test",
            "backend",
            "pytest",
            "-q",
        ],
        check=False,
    )
    q08_ok = (
        "0001_initial_schema (head)" in alembic_cur
        and ruff_proc.returncode == 0
        and pytest_proc.returncode == 0
    )
    results.append(
        {
            "id": "Q08",
            "result": "Đạt" if q08_ok else "Không đạt",
            "executed_at": datetime.now(UTC).isoformat(),
            "commit": commit,
            "details": {
                "alembic_current": alembic_cur,
                "ruff_passed": ruff_proc.returncode == 0,
                "pytest_summary": pytest_proc.stdout.strip().splitlines()[-1] if pytest_proc.stdout else "",
            },
        }
    )
    print(f"[Q08] {'PASS' if q08_ok else 'FAIL'}")

    out_path = EVIDENCE_DIR / "ops-results.json"
    out_path.write_text(json.dumps({"commit": commit, "cases": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    failed = [c["id"] for c in results if c["result"] != "Đạt"]
    print(f"Saved T16 ops results to {out_path}. Failed: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
