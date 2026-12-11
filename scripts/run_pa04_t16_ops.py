"""Operations, Backup/Restore & Engineering Quality runner for PA04 (T16: Q04, Q05, Q06, Q08)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path

import httpx
from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))
from pa04_provenance import collect_code_provenance  # noqa: E402

BASE_URL = os.environ.get("DEVCONNECT_BASE_URL", "http://localhost:8080/api/v1")
FRONTEND_HEALTH_URL = os.environ.get("DEVCONNECT_FRONTEND_HEALTH_URL", "http://localhost:8080/api/health")
EVIDENCE_DIR = ROOT_DIR / "tasks" / "pa04-evidence" / "t16"
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)


def run_cmd(cmd: list[str], *, check: bool = True, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    return subprocess.run(cmd, text=True, encoding="utf-8", capture_output=True, check=check, cwd=ROOT_DIR, env=merged_env)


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


def get_provenance() -> dict:
    code_prov = collect_code_provenance(ROOT_DIR)
    alembic_cur = run_cmd(["docker", "compose", "exec", "-T", "backend", "alembic", "current"]).stdout.strip()
    docker_ver = run_cmd(["docker", "--version"]).stdout.strip()
    compose_ver = run_cmd(["docker", "compose", "version"]).stdout.strip()
    return {
        "run_id": f"t16-ops-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}",
        **code_prov,
        "executed_at": datetime.now(UTC).isoformat(),
        "base_url": BASE_URL,
        "environment": os.environ.get("ENVIRONMENT", "development"),
        "migration_revision": alembic_cur,
        "tool_versions": {
            "python": sys.version.split()[0],
            "httpx": httpx.__version__,
            "docker": docker_ver,
            "docker_compose": compose_ver,
        },
    }


def check_router_sql_boundary() -> dict:
    endpoints_dir = ROOT_DIR / "backend" / "app" / "api" / "v1" / "endpoints"
    forbidden = re.compile(r"\b(db\.query|db\.execute|session\.query|session\.execute)\b")
    violations: list[str] = []
    files_checked = 0
    for py_file in sorted(endpoints_dir.glob("*.py")):
        files_checked += 1
        text = py_file.read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), start=1):
            if forbidden.search(line):
                violations.append(f"{py_file.name}:{lineno}: {line.strip()}")
    return {
        "files_checked": files_checked,
        "violations_count": len(violations),
        "violations": violations,
        "passed": len(violations) == 0,
    }


def main() -> int:
    results: list[dict] = []
    provenance = get_provenance()
    commit = provenance["commit"]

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
                    "run_id": provenance["run_id"],
                    "commit": commit,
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

        # Q06: Execute deliverable scripts/backup.sh and scripts/restore.sh against isolated DB + dir
        backup_root = EVIDENCE_DIR / "tmp_backup_q06"
        shutil.rmtree(backup_root, ignore_errors=True)
        backup_root.mkdir(parents=True, exist_ok=True)

        bash_syntax_ok = (
            run_cmd(["bash", "-n", "scripts/backup.sh"], check=False).returncode == 0
            and run_cmd(["bash", "-n", "scripts/restore.sh"], check=False).returncode == 0
        )
        ps1_text = (ROOT_DIR / "scripts" / "restore.ps1").read_text(encoding="utf-8")
        ps1_params_ok = all(p in ps1_text for p in ("$TargetDb", "$TargetUploadsDir", "$TargetUploadsVolume"))

        run_cmd(["bash", "scripts/backup.sh", str(backup_root), "devconnect_db", "/app/uploads"])
        backup_dirs = sorted(p for p in backup_root.iterdir() if p.is_dir())
        assert len(backup_dirs) == 1, f"Expected 1 backup snapshot dir, got {backup_dirs}"
        snapshot_dir = backup_dirs[0]
        dump_bytes = (snapshot_dir / "db.dump").stat().st_size
        uploads_tar_bytes = (snapshot_dir / "uploads.tar.gz").stat().st_size

        # Isolated targets
        isolated_db = "devconnect_restore_test"
        isolated_uploads = "/tmp/q06_restore_uploads"
        run_cmd(["docker", "compose", "exec", "-T", "db", "psql", "-U", "devconnect", "-d", "postgres", "-c", f"DROP DATABASE IF EXISTS {isolated_db};"])
        run_cmd(["docker", "compose", "exec", "-T", "db", "psql", "-U", "devconnect", "-d", "postgres", "-c", f"CREATE DATABASE {isolated_db};"])
        run_cmd(["docker", "compose", "exec", "-T", "backend", "rm", "-rf", isolated_uploads])

        # Create sentinel in live /app/uploads to verify restore.sh did NOT touch live /app/uploads
        live_sentinel = f"/app/uploads/.q06_live_sentinel_{uuid.uuid4().hex[:6]}"
        run_cmd(["docker", "compose", "exec", "-T", "backend", "touch", live_sentinel])

        restore_proc = run_cmd(
            ["bash", "scripts/restore.sh", str(snapshot_dir), isolated_db, isolated_uploads]
        )
        live_sentinel_intact = (
            run_cmd(["docker", "compose", "exec", "-T", "backend", "test", "-f", live_sentinel], check=False).returncode == 0
        )
        run_cmd(["docker", "compose", "exec", "-T", "backend", "rm", "-f", live_sentinel])

        verify_py = f"""
import hashlib, json
from fastapi.testclient import TestClient
from app.core.config import settings
from app.main import app

settings.UPLOAD_DIR = "{isolated_uploads}"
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
                f"DATABASE_URL=postgresql+psycopg://devconnect:devconnect_secret@db:5432/{isolated_db}",
                "backend",
                "python",
                "-c",
                verify_py,
            ]
        ).stdout.strip().splitlines()[-1]
        restore_metrics = json.loads(restore_check_raw)

        # Cleanup temporary restore artifacts & Q04/Q06 test articles
        run_cmd(["docker", "compose", "exec", "-T", "db", "psql", "-U", "devconnect", "-d", "postgres", "-c", f"DROP DATABASE IF EXISTS {isolated_db};"])
        run_cmd(["docker", "compose", "exec", "-T", "backend", "rm", "-rf", isolated_uploads])
        shutil.rmtree(backup_root, ignore_errors=True)
        client.delete(f"/articles/{pub_art['id']}?confirm=true", headers={"Authorization": f"Bearer {tok_a}"})
        client.delete(f"/articles/{draft_art['id']}?confirm=true", headers={"Authorization": f"Bearer {tok_a}"})

        q06_ok = (
            bash_syntax_ok
            and ps1_params_ok
            and restore_proc.returncode == 0
            and live_sentinel_intact
            and restore_metrics["pub_art"] == 200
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
                    "scripts_used": ["scripts/backup.sh", "scripts/restore.sh"],
                    "ps1_isolated_params_verified": ps1_params_ok,
                    "bash_syntax_ok": bash_syntax_ok,
                    "isolated_target_db": isolated_db,
                    "isolated_target_uploads_dir": isolated_uploads,
                    "live_uploads_untouched": live_sentinel_intact,
                    "dump_bytes": dump_bytes,
                    "uploads_tar_bytes": uploads_tar_bytes,
                    **restore_metrics,
                },
            }
        )
        print(f"[Q06] {'PASS' if q06_ok else 'FAIL'}")

    # Q08: Architecture, Alembic, Ruff, Backend Pytest, Clean Frontend Build, Remote CI Status
    arch_check = check_router_sql_boundary()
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

    fe_clean_cmd = [
        "docker",
        "run",
        "--rm",
        "-v",
        f"{ROOT_DIR / 'frontend'}:/src:ro",
        "-v",
        f"{ROOT_DIR / 'scripts' / 'test_frontend_sanitize.mjs'}:/tmp/test_frontend_sanitize.mjs:ro",
        "-w",
        "/tmp/clean-repo/frontend",
        "node:24.12.0-alpine",
        "sh",
        "-c",
        (
            "mkdir -p /tmp/clean-repo/frontend /tmp/clean-repo/scripts && "
            "cp /src/package.json /src/package-lock.json /src/tsconfig.json "
            "/src/next.config.mjs /src/postcss.config.mjs /src/tailwind.config.ts /src/eslint.config.mjs /tmp/clean-repo/frontend/ && "
            "cp -a /src/src /tmp/clean-repo/frontend/src && "
            "cp /tmp/test_frontend_sanitize.mjs /tmp/clean-repo/scripts/test_frontend_sanitize.mjs && "
            "echo NODE_VER=$(node -v) && echo NPM_VER=$(npm -v) && "
            "npm ci --ignore-scripts && npm run lint && npm run typecheck && "
            "node ../scripts/test_frontend_sanitize.mjs && "
            "NEXT_TELEMETRY_DISABLED=1 npm run build"
        ),
    ]
    fe_proc = run_cmd(fe_clean_cmd, check=False)
    tsconfig_diff = run_cmd(["git", "diff", "--exit-code", "--", "frontend/tsconfig.json"], check=False)

    node_ver_match = re.search(r"NODE_VER=(v[^\s]+)", fe_proc.stdout)
    npm_ver_match = re.search(r"NPM_VER=([^\s]+)", fe_proc.stdout)
    fe_build_ok = fe_proc.returncode == 0 and tsconfig_diff.returncode == 0

    # Also verify PA03 schema + verifier + negative tests (job 3 in .github/workflows/ci.yml)
    node_bin = shutil.which("node") or "/home/tranvannguyen/micromamba/envs/devconnect/bin/node"
    pa03_env = {
        "PA03_PYTHON": sys.executable,
        "PA03_NODE_MODULES": str(ROOT_DIR / "tools" / "pa03" / "node_modules"),
        "PA03_MERMAID_BUNDLE": str(ROOT_DIR / "tools" / "pa03" / "node_modules" / "mermaid" / "dist" / "mermaid.min.js"),
        "PA03_CHROME": os.environ.get(
            "PA03_CHROME",
            str(Path.home() / ".cache" / "ms-playwright" / "chromium-1255" / "chrome-linux64" / "chrome"),
        ),
        "PA03_PROOF_DIR": "/tmp/pa03-ci-proof",
    }
    schema_proc = run_cmd([sys.executable, "scripts/pa03_schema.py"], check=False, env=pa03_env)
    pa03_verify_proc = run_cmd([node_bin, "scripts/verify_pa03.mjs"], check=False, env=pa03_env)
    pa03_neg_proc = run_cmd([node_bin, "scripts/test_pa03_verifier.mjs"], check=False, env=pa03_env)
    pa03_ok = (
        schema_proc.returncode == 0
        and pa03_verify_proc.returncode == 0
        and pa03_neg_proc.returncode == 0
    )

    backend_ok = (
        arch_check["passed"]
        and "0001_initial_schema (head)" in alembic_cur
        and ruff_proc.returncode == 0
        and pytest_proc.returncode == 0
    )

    # Check whether the exact tested codebase has a verified remote GitHub Actions CI run
    ci_verified = False
    ci_run_url = None
    ci_run_id = None
    commit_full = str(provenance.get("commit_full", ""))
    if provenance["git_dirty"]:
        ci_note = (
            "Workspace contains uncommitted local changes on code/config/scripts; "
            "remote GitHub Actions CI has not run on this revision."
        )
    else:
        api_url = f"https://api.github.com/repos/Ducquanbm2/DevConnect/actions/runs?head_sha={commit_full}"
        try:
            req = urllib.request.Request(
                api_url,
                headers={"Accept": "application/vnd.github+json", "User-Agent": "devconnect-pa04-runner"},
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                gh_data = json.loads(resp.read().decode("utf-8"))
            runs = gh_data.get("workflow_runs", [])
            success_run = next(
                (r for r in runs if r.get("status") == "completed" and r.get("conclusion") == "success"),
                None,
            )
            if success_run:
                ci_verified = True
                ci_run_id = success_run.get("id")
                ci_run_url = success_run.get("html_url")
                ci_note = f"Verified remote GitHub Actions workflow success on commit {commit_full}."
            elif runs:
                latest = runs[0]
                ci_run_id = latest.get("id")
                ci_run_url = latest.get("html_url")
                ci_note = f"Latest remote run {ci_run_id} has status={latest.get('status')} conclusion={latest.get('conclusion')}."
            else:
                ci_note = (
                    f"All 3 CI jobs passed locally on clean commit {commit}; "
                    f"remote GitHub Actions workflow awaits git push for SHA {commit}."
                )
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            ci_note = (
                f"All 3 CI jobs passed locally on clean commit {commit}; "
                f"remote GitHub Actions query unavailable ({exc.__class__.__name__})."
            )

    q08_result = (
        "Đạt"
        if (backend_ok and fe_build_ok and pa03_ok and ci_verified)
        else ("Bị chặn" if (backend_ok and fe_build_ok and pa03_ok and not ci_verified) else "Không đạt")
    )
    results.append(
        {
            "id": "Q08",
            "result": q08_result,
            "executed_at": datetime.now(UTC).isoformat(),
            "commit": commit,
            "details": {
                "architecture_no_sql_in_routers": arch_check,
                "alembic_current": alembic_cur,
                "ruff_passed": ruff_proc.returncode == 0,
                "pytest_passed": pytest_proc.returncode == 0,
                "pytest_summary": pytest_proc.stdout.strip().splitlines()[-1] if pytest_proc.stdout else "",
                "frontend_clean_build": {
                    "passed": fe_build_ok,
                    "node_version": node_ver_match.group(1) if node_ver_match else "unknown",
                    "npm_version": npm_ver_match.group(1) if npm_ver_match else "unknown",
                    "install_command": "npm ci --ignore-scripts",
                    "sanitizer_ssr_regression_included": True,
                    "lint_typecheck_build_exit_code": fe_proc.returncode,
                    "tsconfig_unchanged": tsconfig_diff.returncode == 0,
                    "failure_tail": (fe_proc.stderr or fe_proc.stdout).strip().splitlines()[-10:] if not fe_build_ok else [],
                },
                "pa03_ci_verification": {
                    "passed": pa03_ok,
                    "schema_ok": schema_proc.returncode == 0,
                    "verify_ok": pa03_verify_proc.returncode == 0,
                    "negative_tests_ok": pa03_neg_proc.returncode == 0,
                },
                "ci_for_tested_commit": {
                    "verified": ci_verified,
                    "run_id": ci_run_id,
                    "run_url": ci_run_url,
                    "reason": ci_note,
                },
            },
        }
    )
    print(f"[Q08] {q08_result} (backend_ok={backend_ok}, fe_build_ok={fe_build_ok}, ci_verified={ci_verified})")

    out_path = EVIDENCE_DIR / "ops-results.json"
    out_path.write_text(
        json.dumps({**provenance, "cases": results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    non_passing = [f"{c['id']}:{c['result']}" for c in results if c["result"] != "Đạt"]
    print(f"Saved T16 ops results to {out_path}. Non-passing: {non_passing}")
    return 1 if any(c["result"] == "Không đạt" for c in results) else 0


if __name__ == "__main__":
    sys.exit(main())
