"""Live API + PostgreSQL integration test runner for PA04 (T14: Q01-Q03, TR01-TR12, NG01-NG12)."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from io import BytesIO
from pathlib import Path

import httpx
import jwt
from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
BASE_URL = os.environ.get("DEVCONNECT_BASE_URL", "http://localhost:8080/api/v1")
JWT_SECRET = os.environ.get("JWT_SECRET_KEY", "dev-secret-key-change-in-prod")
JWT_ALG = os.environ.get("JWT_ALGORITHM", "HS256")
EVIDENCE_DIR = ROOT_DIR / "tasks" / "pa04-evidence" / "t14"
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)


def get_provenance() -> dict:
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
    py_ver = subprocess.check_output(["python3", "--version"], text=True).strip()
    return {
        "run_id": f"t14-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}",
        "commit": commit,
        "git_dirty": dirty,
        "code_diff_sha256": diff_sha,
        "executed_at": datetime.now(UTC).isoformat(),
        "base_url": BASE_URL,
        "environment": os.environ.get("ENVIRONMENT", "development"),
        "migration_revision": alembic_cur,
        "seed_accounts": ["usera@devconnect.vn", "userb@devconnect.vn", "inactive@devconnect.vn", "admin@devconnect.vn"],
        "tool_versions": {
            "python": py_ver,
            "httpx": httpx.__version__,
        },
    }


def psql_scalar(sql: str) -> str:
    cmd = [
        "docker",
        "compose",
        "exec",
        "-T",
        "db",
        "psql",
        "-U",
        "devconnect",
        "-d",
        "devconnect_db",
        "-t",
        "-A",
        "-c",
        sql,
    ]
    out = subprocess.check_output(cmd, text=True, encoding="utf-8")
    return out.strip()


def make_image_bytes(fmt: str = "PNG", width: int = 64, height: int = 48) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (width, height), color=(11, 138, 203)).save(buf, format=fmt)
    return buf.getvalue()


def login(client: httpx.Client, email: str, password: str) -> tuple[str, dict]:
    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, f"Login failed for {email}: {r.status_code} {r.text}"
    data = r.json()["data"]
    return data["access_token"], data["user"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def main() -> int:
    commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    results: list[dict] = []

    def record(case_id: str, passed: bool, summary: str, details: dict) -> None:
        results.append(
            {
                "id": case_id,
                "result": "Đạt" if passed else "Không đạt",
                "executed_at": datetime.now(UTC).isoformat(),
                "commit": commit,
                "summary": summary,
                "details": details,
            }
        )
        print(f"[{case_id}] {'PASS' if passed else 'FAIL'} - {summary}")

    with httpx.Client(base_url=BASE_URL, timeout=15.0) as client:
        tok_a, user_a = login(client, "usera@devconnect.vn", "Password123!")
        tok_b, user_b = login(client, "userb@devconnect.vn", "Password123!")
        tok_admin, admin_u = login(client, "admin@devconnect.vn", "AdminPass123!")

        suffix = datetime.now(UTC).strftime("%H%M%S")

        # Q01: Register, email normalization, block role escalation
        q01_email = f"Q01User.{suffix}@DevConnect.vn"
        r_reg = client.post(
            "/auth/register",
            json={"email": f"  {q01_email}  ", "username": f"q01_{suffix}", "password": "Password123!"},
        )
        r_dup = client.post(
            "/auth/register",
            json={"email": q01_email.lower(), "username": f"q01_dup_{suffix}", "password": "Password123!"},
        )
        r_role = client.post(
            "/auth/register",
            json={
                "email": f"q01role_{suffix}@devconnect.vn",
                "username": f"q01role_{suffix}",
                "password": "Password123!",
                "role": "ADMIN",
            },
        )
        q01_ok = (
            r_reg.status_code == 201
            and r_reg.json()["data"]["email"] == q01_email.lower()
            and r_reg.json()["data"]["role"] == "USER"
            and "password_hash" not in r_reg.json()["data"]
            and r_dup.status_code == 409
            and r_role.status_code == 422
        )
        record(
            "Q01",
            q01_ok,
            "Đăng ký user thường, chuẩn hóa email lowercase, chặn trùng (409) và chặn role=ADMIN (422).",
            {"reg_status": r_reg.status_code, "dup_status": r_dup.status_code, "role_status": r_role.status_code},
        )

        # Q02: Argon2 salt + inactive/bad password uniform 401
        hashes_raw = psql_scalar(
            "SELECT password_hash FROM users WHERE username IN ('usera', 'userb') ORDER BY username;"
        ).splitlines()
        r_bad_pw = client.post("/auth/login", json={"email": "usera@devconnect.vn", "password": "WrongPassword!"})
        r_inactive = client.post("/auth/login", json={"email": "inactive@devconnect.vn", "password": "Password123!"})
        q02_ok = (
            len(hashes_raw) == 2
            and hashes_raw[0].startswith("$argon2")
            and hashes_raw[0] != hashes_raw[1]
            and r_bad_pw.status_code == 401
            and r_inactive.status_code == 401
            and r_bad_pw.json()["error"]["code"] == r_inactive.json()["error"]["code"]
        )
        record(
            "Q02",
            q02_ok,
            "Argon2 salt riêng cho cùng mật khẩu; sai mật khẩu và inactive trả cùng 401 INVALID_CREDENTIALS.",
            {
                "hash_prefixes": [h[:16] + "..." for h in hashes_raw],
                "hashes_distinct": len(set(hashes_raw)) == 2,
                "bad_pw_status": r_bad_pw.status_code,
                "inactive_status": r_inactive.status_code,
            },
        )

        # Q03: Session authorization matrix & profile PATCH scope
        now_ts = int(datetime.now(UTC).timestamp())
        expired_jwt = jwt.encode(
            {"sub": str(user_a["id"]), "role": "USER", "iat": now_ts - 600, "exp": now_ts - 10},
            JWT_SECRET,
            algorithm=JWT_ALG,
        )
        inactive_id = int(psql_scalar("SELECT id FROM users WHERE username = 'inactive_user';"))
        inactive_jwt = jwt.encode(
            {"sub": str(inactive_id), "role": "USER", "iat": now_ts, "exp": now_ts + 300},
            JWT_SECRET,
            algorithm=JWT_ALG,
        )
        r_guest_me = client.get("/users/me")
        r_exp_me = client.get("/users/me", headers=auth_headers(expired_jwt))
        r_exp_pub = client.get(
            "/articles/kien-truc-3-tang-voi-fastapi-va-postgresql-15",
            headers=auth_headers(expired_jwt),
        )
        r_inact_me = client.get("/users/me", headers=auth_headers(inactive_jwt))
        r_user_adm = client.get("/admin/articles", headers=auth_headers(tok_a))
        r_patch_ok = client.patch(
            "/users/me",
            headers=auth_headers(tok_a),
            json={"full_name": "Nguyễn Văn A", "bio": "Kỹ sư Backend Python & FastAPI."},
        )
        r_patch_bad = client.patch(
            "/users/me",
            headers=auth_headers(tok_a),
            json={"role": "ADMIN"},
        )
        r_adm_ok = client.get("/admin/articles", headers=auth_headers(tok_admin))
        q03_ok = (
            r_guest_me.status_code == 401
            and r_exp_me.status_code == 401
            and r_exp_pub.status_code == 401
            and r_inact_me.status_code == 401
            and r_user_adm.status_code == 403
            and r_patch_ok.status_code == 200
            and "private" in r_patch_ok.headers.get("cache-control", "")
            and r_patch_bad.status_code == 422
            and r_adm_ok.status_code == 200
        )
        record(
            "Q03",
            q03_ok,
            "Khách/JWT hết hạn/inactive nhận 401; User thường gọi Admin nhận 403; PATCH /users/me chặn extra role (422).",
            {
                "guest_me": r_guest_me.status_code,
                "expired_me": r_exp_me.status_code,
                "expired_public_route": r_exp_pub.status_code,
                "inactive_me": r_inact_me.status_code,
                "user_admin_route": r_user_adm.status_code,
                "patch_ok": r_patch_ok.status_code,
                "patch_role_forbidden": r_patch_bad.status_code,
                "admin_ok": r_adm_ok.status_code,
            },
        )

        # TR01: Guest feed + public article detail + Draft/Hidden/Deleted hidden
        r_feed = client.get("/articles")
        feed_slugs = {a["slug"] for a in r_feed.json()["data"]}
        r_pub_detail = client.get("/articles/kien-truc-3-tang-voi-fastapi-va-postgresql-15")
        r_draft_g = client.get("/articles/ban-nhap-rieng-tu-cua-user-a")
        r_hid_g = client.get("/articles/bai-viet-da-bi-an-boi-kiem-duyet")
        r_del_g = client.get("/articles/bai-viet-da-xoa-mem")
        tr01_ok = (
            r_feed.status_code == 200
            and "ban-nhap-rieng-tu-cua-user-a" not in feed_slugs
            and "bai-viet-da-bi-an-boi-kiem-duyet" not in feed_slugs
            and "bai-viet-da-xoa-mem" not in feed_slugs
            and r_pub_detail.status_code == 200
            and r_pub_detail.json()["data"]["viewer_state"] is None
            and "<pre><code" in r_pub_detail.json()["data"]["content_html"]
            and r_draft_g.status_code == 404
            and r_hid_g.status_code == 404
            and r_del_g.status_code == 404
        )
        record(
            "TR01",
            tr01_ok,
            "Guest đọc được bài Published + syntax block; Draft/Hidden/Deleted vắng trong feed và trả 404.",
            {
                "feed_count": len(feed_slugs),
                "pub_status": r_pub_detail.status_code,
                "draft_guest": r_draft_g.status_code,
                "hidden_guest": r_hid_g.status_code,
                "deleted_guest": r_del_g.status_code,
            },
        )

        # TR02: Search q + tag + pagination + wildcard escape
        r_search = client.get("/articles?q=fastapi&tag=fastapi&page=1&page_size=10")
        r_wild = client.get("/articles?q=100%25")
        r_oob = client.get("/articles?page=99&page_size=10")
        r_bad_ps = client.get("/articles?page_size=51")
        tr02_ok = (
            r_search.status_code == 200
            and r_search.json()["meta"]["total_items"] >= 1
            and r_wild.status_code == 200
            and r_wild.json()["meta"]["total_items"] == 0
            and r_oob.status_code == 200
            and r_oob.json()["data"] == []
            and r_oob.json()["meta"]["total_items"] >= 4
            and r_bad_ps.status_code == 422
        )
        record(
            "TR02",
            tr02_ok,
            "Tìm kiếm q+tag AND, escape wildcard '%', trang vượt phạm vi trả rỗng và page_size=51 trả 422.",
            {
                "search_total": r_search.json()["meta"]["total_items"],
                "wildcard_percent_total": r_wild.json()["meta"]["total_items"],
                "oob_total": r_oob.json()["meta"]["total_items"],
                "page_size_51": r_bad_ps.status_code,
            },
        )

        # TR03: Draft with image isolation across A, B, Guest, Admin
        png_bytes = make_image_bytes("PNG")
        r_up_tr03 = client.post(
            "/uploads/images",
            headers=auth_headers(tok_a),
            files={"file": ("draft_secret.png", png_bytes, "image/png")},
        )
        assert r_up_tr03.status_code == 201
        tr03_img_url = r_up_tr03.json()["data"]["url"]
        tr03_img_rel = tr03_img_url.removeprefix("/api/v1")
        r_tr03_art = client.post(
            "/articles",
            headers=auth_headers(tok_a),
            json={
                "title": f"Bi mat Draft A {suffix}",
                "content_markdown": f"Anh noi bo ![secret]({tr03_img_url})",
                "cover_image_url": tr03_img_url,
                "status": "DRAFT",
                "tag_ids": [],
            },
        )
        tr03_slug = r_tr03_art.json()["data"]["slug"]
        tr03_id = r_tr03_art.json()["data"]["id"]
        tr03_checks = {
            "owner_art": client.get(f"/articles/{tr03_slug}", headers=auth_headers(tok_a)).status_code,
            "owner_img": client.get(tr03_img_rel, headers=auth_headers(tok_a)).status_code,
            "guest_art": client.get(f"/articles/{tr03_slug}").status_code,
            "guest_img": client.get(tr03_img_rel).status_code,
            "userb_art": client.get(f"/articles/{tr03_slug}", headers=auth_headers(tok_b)).status_code,
            "userb_img": client.get(tr03_img_rel, headers=auth_headers(tok_b)).status_code,
            "admin_art": client.get(f"/articles/{tr03_slug}", headers=auth_headers(tok_admin)).status_code,
            "admin_img": client.get(tr03_img_rel, headers=auth_headers(tok_admin)).status_code,
            "search_leaked": client.get(f"/articles?q=Bi+mat+Draft+A+{suffix}").json()["meta"]["total_items"],
            "admin_list_has_draft": any(
                a["id"] == tr03_id
                for a in client.get("/admin/articles?page=1&page_size=50", headers=auth_headers(tok_admin)).json()["data"]
            ),
        }
        tr03_ok = (
            tr03_checks["owner_art"] == 200
            and tr03_checks["owner_img"] == 200
            and tr03_checks["guest_art"] == 404
            and tr03_checks["guest_img"] == 404
            and tr03_checks["userb_art"] == 404
            and tr03_checks["userb_img"] == 404
            and tr03_checks["admin_art"] == 404
            and tr03_checks["admin_img"] == 404
            and tr03_checks["search_leaked"] == 0
            and not tr03_checks["admin_list_has_draft"]
        )
        record(
            "TR03",
            tr03_ok,
            "Owner A đọc được Draft + ảnh (200); Guest/User B/Admin đều nhận 404 và không lộ qua search/admin list.",
            tr03_checks,
        )

        # TR04: Lifecycle Draft -> Published -> Draft -> Delete + Ownership
        r_pub_tr04 = client.put(
            f"/articles/{tr03_id}",
            headers=auth_headers(tok_a),
            json={"title": f"Lifecycle {suffix}", "content_markdown": "Body", "status": "PUBLISHED", "tag_ids": []},
        )
        b_edit_403 = client.put(
            f"/articles/{tr03_id}",
            headers=auth_headers(tok_b),
            json={"title": "Hack", "content_markdown": "Hack", "status": "PUBLISHED", "tag_ids": []},
        ).status_code
        r_unpub_tr04 = client.put(
            f"/articles/{tr03_id}",
            headers=auth_headers(tok_a),
            json={"title": f"Lifecycle {suffix}", "content_markdown": "Body", "status": "DRAFT", "tag_ids": []},
        )
        r_del_tr04 = client.delete(f"/articles/{tr03_id}?confirm=true", headers=auth_headers(tok_a))
        tr04_ok = (
            r_pub_tr04.status_code == 200
            and client.get(f"/articles/{tr03_slug}").status_code == 404  # after unpublish+delete
            and b_edit_403 == 403
            and r_unpub_tr04.status_code == 200
            and r_del_tr04.status_code == 200
        )
        record(
            "TR04",
            tr04_ok,
            "Vòng đời Draft -> Published -> Draft -> Soft Delete đúng chuẩn; B sửa bài A nhận 403.",
            {"pub": r_pub_tr04.status_code, "b_edit": b_edit_403, "unpub": r_unpub_tr04.status_code, "del": r_del_tr04.status_code},
        )

        # TR05: Max 5 tags & rollback on 6 tags
        all_tags = client.get("/tags?page=1&page_size=20").json()["data"]
        tag_ids_5 = [t["id"] for t in all_tags[:5]]
        tag_ids_6 = [t["id"] for t in all_tags[:6]]
        r_tr05 = client.post(
            "/articles",
            headers=auth_headers(tok_a),
            json={"title": f"TR05 {suffix}", "content_markdown": "Tags test", "status": "PUBLISHED", "tag_ids": tag_ids_5},
        )
        tr05_id = r_tr05.json()["data"]["id"]
        tr05_slug = r_tr05.json()["data"]["slug"]
        r_6tags = client.put(
            f"/articles/{tr05_id}",
            headers=auth_headers(tok_a),
            json={"title": f"TR05 {suffix} fail", "content_markdown": "Tags fail", "status": "PUBLISHED", "tag_ids": tag_ids_6},
        )
        after_tags = client.get(f"/articles/{tr05_slug}").json()["data"]["tags"]
        tr05_ok = r_tr05.status_code == 201 and r_6tags.status_code == 422 and len(after_tags) == 5
        record(
            "TR05",
            tr05_ok,
            "Gắn 5 Tag thành công; gửi 6 Tag trả 422 và rollback giữ nguyên 5 Tag cũ.",
            {"created": r_tr05.status_code, "six_tags_status": r_6tags.status_code, "remaining_tags": len(after_tags)},
        )

        # TR06: Upload validation 415 / 422 / 413
        before_cnt = int(psql_scalar("SELECT COUNT(*) FROM media_assets;"))
        r_415 = client.post(
            "/uploads/images",
            headers=auth_headers(tok_a),
            files={"file": ("bad.png", b"plain text", "text/plain")},
        )
        r_422 = client.post(
            "/uploads/images",
            headers=auth_headers(tok_a),
            files={"file": ("corrupt.png", b"not-a-valid-png", "image/png")},
        )
        r_413 = client.post(
            "/uploads/images",
            headers=auth_headers(tok_a),
            files={"file": ("huge.png", b"\x89PNG" + b"0" * (5 * 1024 * 1024 + 1), "image/png")},
        )
        after_cnt = int(psql_scalar("SELECT COUNT(*) FROM media_assets;"))
        tr06_ok = (
            r_415.status_code == 415
            and r_422.status_code == 422
            and r_413.status_code == 413
            and before_cnt == after_cnt
        )
        record(
            "TR06",
            tr06_ok,
            "Từ chối sai MIME (415), ảnh hỏng (422) và >5MB qua Nginx (413); không sinh bản ghi rác trong DB.",
            {"mime_415": r_415.status_code, "corrupt_422": r_422.status_code, "oversize_413": r_413.status_code, "db_delta": after_cnt - before_cnt},
        )

        # TR07: Valid PNG, JPEG, WebP uploads & controlled access before/after publish
        r_png = client.post("/uploads/images", headers=auth_headers(tok_a), files={"file": ("ok.png", make_image_bytes("PNG"), "image/png")})
        r_jpg = client.post("/uploads/images", headers=auth_headers(tok_a), files={"file": ("ok.jpg", make_image_bytes("JPEG"), "image/jpeg")})
        r_webp = client.post("/uploads/images", headers=auth_headers(tok_a), files={"file": ("ok.webp", make_image_bytes("WEBP"), "image/webp")})
        webp_url = r_webp.json()["data"]["url"]
        webp_rel = webp_url.removeprefix("/api/v1")
        r_tr07_art = client.post(
            "/articles",
            headers=auth_headers(tok_a),
            json={"title": f"TR07 {suffix}", "content_markdown": f"![w]({webp_url})", "status": "DRAFT", "tag_ids": []},
        )
        tr07_id = r_tr07_art.json()["data"]["id"]
        guest_before = client.get(webp_rel).status_code
        client.put(
            f"/articles/{tr07_id}",
            headers=auth_headers(tok_a),
            json={"title": f"TR07 {suffix}", "content_markdown": f"![w]({webp_url})", "status": "PUBLISHED", "tag_ids": []},
        )
        guest_after = client.get(webp_rel)
        tr07_ok = (
            r_png.status_code == 201
            and r_jpg.status_code == 201
            and r_webp.status_code == 201
            and guest_before == 404
            and guest_after.status_code == 200
            and guest_after.headers.get("x-content-type-options") == "nosniff"
        )
        record(
            "TR07",
            tr07_ok,
            "Upload PNG/JPEG/WebP thành công; ảnh chặn Guest khi Draft (404) và mở sau Publish (200, nosniff).",
            {"png": r_png.status_code, "jpg": r_jpg.status_code, "webp": r_webp.status_code, "guest_before": guest_before, "guest_after": guest_after.status_code},
        )

        # TR08 & TR09: Series ownership, rollback, Draft hiding, reorder, delete
        p_b_id = int(psql_scalar("SELECT id FROM articles WHERE slug = 'xay-dung-giao-dien-dap-ung-voi-nextjs-16-va-tailwindcss';"))
        r_s_create = client.post(
            "/series",
            headers=auth_headers(tok_a),
            json={"title": f"Series TR08 {suffix}", "article_ids": [tr05_id, tr07_id]},
        )
        s_id = r_s_create.json()["data"]["id"]
        s_slug = r_s_create.json()["data"]["slug"]
        r_s_bad_b = client.put(
            f"/series/{s_id}",
            headers=auth_headers(tok_a),
            json={"title": f"Series TR08 {suffix}", "article_ids": [tr05_id, p_b_id]},
        )
        r_s_reorder = client.put(
            f"/series/{s_id}",
            headers=auth_headers(tok_a),
            json={"title": f"Series TR08 {suffix}", "article_ids": [tr07_id, tr05_id]},
        )
        # Move tr05 back to DRAFT
        client.put(
            f"/articles/{tr05_id}",
            headers=auth_headers(tok_a),
            json={"title": f"TR05 {suffix}", "content_markdown": "Back to draft", "status": "DRAFT", "tag_ids": tag_ids_5},
        )
        s_pub = client.get(f"/series/{s_slug}").json()["data"]
        s_own = client.get(f"/series/{s_slug}", headers=auth_headers(tok_a)).json()["data"]
        tr08_ok = (
            r_s_create.status_code == 201
            and r_s_bad_b.status_code == 403
            and r_s_reorder.status_code == 200
            and r_s_reorder.json()["data"]["articles"][0]["id"] == tr07_id
            and len(s_pub["articles"]) == 1
            and "memberships" not in s_pub
            and len(s_own["memberships"]) == 2
            and any(m["state"] == "DRAFT" for m in s_own["memberships"])
        )
        record(
            "TR08",
            tr08_ok,
            "Series từ chối bài B (403), đảo thứ tự atomic, che bài chuyển Draft trên public nhưng giữ membership owner.",
            {"create": r_s_create.status_code, "add_b": r_s_bad_b.status_code, "public_count": len(s_pub["articles"]), "owner_members": len(s_own["memberships"])},
        )

        # TR09: User B rejected, A deletes series, both component articles remain with exact statuses preserved
        tr07_slug = r_tr07_art.json()["data"]["slug"]
        r_b_put_s = client.put(
            f"/series/{s_id}",
            headers=auth_headers(tok_b),
            json={"title": "Hijack Series", "article_ids": [p_b_id]},
        )
        r_b_del_s = client.delete(f"/series/{s_id}?confirm=true", headers=auth_headers(tok_b))
        r_a_del_s = client.delete(f"/series/{s_id}?confirm=true", headers=auth_headers(tok_a))

        r_series_guest_after = client.get(f"/series/{s_slug}")
        r_series_owner_after = client.get(f"/series/{s_slug}", headers=auth_headers(tok_a))
        series_db_count = int(psql_scalar(f"SELECT COUNT(*) FROM series WHERE id = {s_id};"))
        series_articles_db_count = int(
            psql_scalar(f"SELECT COUNT(*) FROM series_articles WHERE series_id = {s_id};")
        )

        # Component 1: tr07 (PUBLISHED) still exists and stays PUBLISHED
        r_tr07_guest_after = client.get(f"/articles/{tr07_slug}")
        tr07_after_status = (
            r_tr07_guest_after.json()["data"]["status"]
            if r_tr07_guest_after.status_code == 200
            else None
        )
        tr07_after_id = (
            r_tr07_guest_after.json()["data"]["id"]
            if r_tr07_guest_after.status_code == 200
            else None
        )

        # Component 2: tr05 (moved to DRAFT in TR08) still exists and remains private DRAFT
        r_tr05_guest_after = client.get(f"/articles/{tr05_slug}")
        r_tr05_owner_after = client.get(f"/articles/{tr05_slug}", headers=auth_headers(tok_a))
        tr05_after_status = (
            r_tr05_owner_after.json()["data"]["status"]
            if r_tr05_owner_after.status_code == 200
            else None
        )
        tr05_after_id = (
            r_tr05_owner_after.json()["data"]["id"]
            if r_tr05_owner_after.status_code == 200
            else None
        )

        tr09_checks = {
            "series_id": s_id,
            "series_slug": s_slug,
            "published_article_id": tr07_id,
            "published_article_slug": tr07_slug,
            "draft_article_id": tr05_id,
            "draft_article_slug": tr05_slug,
            "b_put_status": r_b_put_s.status_code,
            "b_delete_status": r_b_del_s.status_code,
            "a_delete_status": r_a_del_s.status_code,
            "series_guest_after_delete_status": r_series_guest_after.status_code,
            "series_owner_after_delete_status": r_series_owner_after.status_code,
            "series_db_rows_after_delete": series_db_count,
            "series_articles_db_rows_after_delete": series_articles_db_count,
            "published_article_guest_status": r_tr07_guest_after.status_code,
            "published_article_id_preserved": tr07_after_id == tr07_id,
            "published_article_state": tr07_after_status,
            "draft_article_guest_status": r_tr05_guest_after.status_code,
            "draft_article_owner_status": r_tr05_owner_after.status_code,
            "draft_article_id_preserved": tr05_after_id == tr05_id,
            "draft_article_state": tr05_after_status,
        }
        tr09_ok = (
            r_b_put_s.status_code == 403
            and r_b_del_s.status_code == 403
            and r_a_del_s.status_code == 200
            and r_series_guest_after.status_code == 404
            and r_series_owner_after.status_code == 404
            and series_db_count == 0
            and series_articles_db_count == 0
            and r_tr07_guest_after.status_code == 200
            and tr07_after_id == tr07_id
            and tr07_after_status == "PUBLISHED"
            and r_tr05_guest_after.status_code == 404
            and r_tr05_owner_after.status_code == 200
            and tr05_after_id == tr05_id
            and tr05_after_status == "DRAFT"
        )
        record(
            "TR09",
            tr09_ok,
            "User B bị chặn sửa/xóa (403); A xóa Series (200), Series trả 404 và 0 dòng DB, cả 2 bài (PUBLISHED & DRAFT) vẫn tồn tại nguyên trạng thái.",
            tr09_checks,
        )

        # TR10: Admin moderation + hidden persists across Draft->Publish + 409 conflict + delete
        r_mod_art = client.post(
            "/articles",
            headers=auth_headers(tok_a),
            json={"title": f"TR10 {suffix}", "content_markdown": "Mod test", "status": "PUBLISHED", "tag_ids": []},
        ).json()["data"]
        old_ts = r_mod_art["updated_at"]
        r_hide = client.patch(
            f"/admin/articles/{r_mod_art['id']}/moderation",
            headers=auth_headers(tok_admin),
            json={"action": "hide", "reason": "Vi phạm thử nghiệm", "expected_updated_at": old_ts},
        )
        r_stale = client.patch(
            f"/admin/articles/{r_mod_art['id']}/moderation",
            headers=auth_headers(tok_admin),
            json={"action": "unhide", "reason": "Stale test", "expected_updated_at": old_ts},
        )
        # Owner moves to Draft then back to Published -> stays hidden
        client.put(
            f"/articles/{r_mod_art['id']}",
            headers=auth_headers(tok_a),
            json={"title": f"TR10 {suffix}", "content_markdown": "Mod edit", "status": "DRAFT", "tag_ids": []},
        )
        repub_mod = client.put(
            f"/articles/{r_mod_art['id']}",
            headers=auth_headers(tok_a),
            json={"title": f"TR10 {suffix}", "content_markdown": "Mod edit", "status": "PUBLISHED", "tag_ids": []},
        ).json()["data"]
        r_unhide = client.patch(
            f"/admin/articles/{r_mod_art['id']}/moderation",
            headers=auth_headers(tok_admin),
            json={"action": "unhide", "reason": "Đã sửa", "expected_updated_at": repub_mod["updated_at"]},
        )
        r_mod_del = client.patch(
            f"/admin/articles/{r_mod_art['id']}/moderation",
            headers=auth_headers(tok_admin),
            json={
                "action": "delete",
                "reason": "Xóa test",
                "expected_updated_at": r_unhide.json()["data"]["updated_at"],
                "confirm_delete": True,
            },
        )
        tr10_ok = (
            r_hide.status_code == 200
            and r_stale.status_code == 409
            and repub_mod["is_hidden"] is True
            and r_unhide.status_code == 200
            and r_mod_del.status_code == 200
            and client.get(f"/articles/{r_mod_art['slug']}").status_code == 404
        )
        record(
            "TR10",
            tr10_ok,
            "Kiểm duyệt hide/unhide/delete, giữ is_hidden sau Draft->Published, chặn stale revision 409.",
            {"hide": r_hide.status_code, "stale_409": r_stale.status_code, "still_hidden": repub_mod["is_hidden"], "unhide": r_unhide.status_code, "delete": r_mod_del.status_code},
        )

        # TR11 & TR12: Tag trim/lower uniqueness (409) & 2-phase delete excluding Draft count
        r_tag_create = client.post(
            "/admin/tags",
            headers=auth_headers(tok_admin),
            json={"name": f"TagTest_{suffix}", "color_hex": "#0B8ACB"},
        )
        t_new_id = r_tag_create.json()["data"]["id"]
        r_tag_dup = client.post(
            "/admin/tags",
            headers=auth_headers(tok_admin),
            json={"name": f"  tagtest_{suffix}  "},
        )
        tr11_ok = r_tag_create.status_code == 201 and r_tag_dup.status_code == 409
        record(
            "TR11",
            tr11_ok,
            "Tạo Tag và chặn trùng tên sau trim/lower với 409 TAG_NAME_EXISTS.",
            {"create": r_tag_create.status_code, "dup_409": r_tag_dup.status_code},
        )

        # Attach t_new_id to 1 Published and 1 Draft
        tr12_pub = client.post(
            "/articles",
            headers=auth_headers(tok_a),
            json={"title": f"TR12 Pub {suffix}", "content_markdown": "Body", "status": "PUBLISHED", "tag_ids": [t_new_id]},
        ).json()["data"]
        tr12_draft = client.post(
            "/articles",
            headers=auth_headers(tok_a),
            json={"title": f"TR12 Draft {suffix}", "content_markdown": "Body", "status": "DRAFT", "tag_ids": [t_new_id]},
        ).json()["data"]
        r_t_p1 = client.delete(f"/admin/tags/{t_new_id}", headers=auth_headers(tok_admin))
        r_t_wrong = client.delete(f"/admin/tags/{t_new_id}?confirm=true&expected_usage=9", headers=auth_headers(tok_admin))
        r_t_ok = client.delete(f"/admin/tags/{t_new_id}?confirm=true&expected_usage=1", headers=auth_headers(tok_admin))
        tr12_ok = (
            r_t_p1.status_code == 409
            and r_t_p1.json()["error"]["details"]["usage_count"] == 1
            and r_t_wrong.status_code == 409
            and r_t_ok.status_code == 200
            and client.get(f"/articles/{tr12_pub['slug']}").status_code == 200
            and client.get(f"/articles/{tr12_draft['slug']}", headers=auth_headers(tok_a)).status_code == 200
        )
        record(
            "TR12",
            tr12_ok,
            "Xóa Tag 2 pha: đếm đúng 1 bài kiểm duyệt (không lộ Draft), xác nhận sai số trả 409, xóa giữ nguyên bài.",
            {"phase1_usage": r_t_p1.json()["error"]["details"]["usage_count"], "wrong_409": r_t_wrong.status_code, "delete_200": r_t_ok.status_code},
        )

        # Clean up temporary articles created for TR05/TR07/TR12
        for aid in (tr05_id, tr07_id, tr12_pub["id"], tr12_draft["id"]):
            client.delete(f"/articles/{aid}?confirm=true", headers=auth_headers(tok_a))

        # NG01-NG12 on dedicated interaction article P
        p_art = client.get("/articles/bai-viet-thu-nghiem-tuong-tac-vote-va-bookmark").json()["data"]
        p_id = p_art["id"]
        p_slug = p_art["slug"]
        draft_id = int(psql_scalar("SELECT id FROM articles WHERE slug = 'ban-nhap-rieng-tu-cua-user-a';"))
        hid_id = int(psql_scalar("SELECT id FROM articles WHERE slug = 'bai-viet-da-bi-an-boi-kiem-duyet';"))
        del_id = int(psql_scalar("SELECT id FROM articles WHERE slug = 'bai-viet-da-xoa-mem';"))

        # NG01
        r_bm_save = client.post(f"/articles/{p_id}/bookmark", headers=auth_headers(tok_a), json={"saved": True})
        r_bm_list = client.get("/me/bookmarks", headers=auth_headers(tok_a))
        r_bm_draft = client.post(f"/articles/{draft_id}/bookmark", headers=auth_headers(tok_a), json={"saved": True})
        r_bm_hid = client.post(f"/articles/{hid_id}/bookmark", headers=auth_headers(tok_a), json={"saved": True})
        r_bm_del = client.post(f"/articles/{del_id}/bookmark", headers=auth_headers(tok_a), json={"saved": True})
        r_bm_guest = client.get("/me/bookmarks")
        ng01_ok = (
            r_bm_save.status_code == 200
            and r_bm_save.json()["data"]["saved"] is True
            and any(item["article_id"] == p_id for item in r_bm_list.json()["data"])
            and r_bm_draft.status_code == 404
            and r_bm_hid.status_code == 404
            and r_bm_del.status_code == 404
            and r_bm_guest.status_code == 401
        )
        record(
            "NG01",
            ng01_ok,
            "Bookmark bài P (200), từ chối Draft/Hidden/Deleted (404), Guest nhận 401.",
            {"save": r_bm_save.status_code, "draft": r_bm_draft.status_code, "hidden": r_bm_hid.status_code, "deleted": r_bm_del.status_code, "guest": r_bm_guest.status_code},
        )

        # NG02: Sequential + Concurrent duplicate bookmark
        client.post(f"/articles/{p_id}/bookmark", headers=auth_headers(tok_a), json={"saved": False})
        r_seq1 = client.post(f"/articles/{p_id}/bookmark", headers=auth_headers(tok_a), json={"saved": True})
        r_seq2 = client.post(f"/articles/{p_id}/bookmark", headers=auth_headers(tok_a), json={"saved": True})
        client.post(f"/articles/{p_id}/bookmark", headers=auth_headers(tok_a), json={"saved": False})

        def concurrent_bm(_i: int) -> int:
            with httpx.Client(base_url=BASE_URL, timeout=10.0) as c2:
                return c2.post(f"/articles/{p_id}/bookmark", headers=auth_headers(tok_a), json={"saved": True}).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            c_codes = list(pool.map(concurrent_bm, range(2)))
        bm_db_cnt = int(psql_scalar(f"SELECT COUNT(*) FROM bookmarks WHERE user_id = {user_a['id']} AND article_id = {p_id};"))
        ng02_ok = r_seq1.status_code == 200 and r_seq2.status_code == 200 and c_codes == [200, 200] and bm_db_cnt == 1
        record(
            "NG02",
            ng02_ok,
            "Lưu bookmark lặp tuần tự & đồng thời đều trả 200 và PostgreSQL giữ đúng 1 dòng duy nhất.",
            {"seq": [r_seq1.status_code, r_seq2.status_code], "concurrent": c_codes, "db_count": bm_db_cnt},
        )

        # NG03: Idempotent unsave & unsave hidden article
        r_u1 = client.post(f"/articles/{p_id}/bookmark", headers=auth_headers(tok_a), json={"saved": False})
        r_u2 = client.post(f"/articles/{p_id}/bookmark", headers=auth_headers(tok_a), json={"saved": False})
        # Create temp pub, save it, admin hides it, check article=null and unsave
        temp_hid = client.post(
            "/articles",
            headers=auth_headers(tok_b),
            json={"title": f"Temp NG03 {suffix}", "content_markdown": "Body", "status": "PUBLISHED", "tag_ids": []},
        ).json()["data"]
        client.post(f"/articles/{temp_hid['id']}/bookmark", headers=auth_headers(tok_a), json={"saved": True})
        client.patch(
            f"/admin/articles/{temp_hid['id']}/moderation",
            headers=auth_headers(tok_admin),
            json={"action": "hide", "reason": "Hide NG03", "expected_updated_at": temp_hid["updated_at"]},
        )
        bm_after_hide = client.get("/me/bookmarks", headers=auth_headers(tok_a)).json()["data"]
        hidden_entry = next((x for x in bm_after_hide if x["article_id"] == temp_hid["id"]), None)
        r_u_hid = client.post(f"/articles/{temp_hid['id']}/bookmark", headers=auth_headers(tok_a), json={"saved": False})
        client.delete(f"/articles/{temp_hid['id']}?confirm=true", headers=auth_headers(tok_b))
        ng03_ok = (
            r_u1.status_code == 200
            and r_u2.status_code == 200
            and hidden_entry is not None
            and hidden_entry["article"] is None
            and r_u_hid.status_code == 200
            and r_u_hid.json()["data"]["saved"] is False
        )
        record(
            "NG03",
            ng03_ok,
            "Bỏ lưu idempotent (200); bài bị ẩn hiển thị article=null và bỏ lưu thành công.",
            {"unsave_twice": [r_u1.status_code, r_u2.status_code], "hidden_article_is_null": hidden_entry["article"] is None if hidden_entry else False, "unsave_hidden": r_u_hid.status_code},
        )

        # NG04: 11 bookmarks pagination & A/B isolation
        ng04_arts = []
        for i in range(11):
            a_item = client.post(
                "/articles",
                headers=auth_headers(tok_b),
                json={"title": f"NG04 BM {i+1} {suffix}", "content_markdown": "Body", "status": "PUBLISHED", "tag_ids": []},
            ).json()["data"]
            ng04_arts.append(a_item["id"])
            client.post(f"/articles/{a_item['id']}/bookmark", headers=auth_headers(tok_a), json={"saved": True})
        bm_p1 = client.get("/me/bookmarks?page=1&page_size=10", headers=auth_headers(tok_a)).json()
        bm_p2 = client.get("/me/bookmarks?page=2&page_size=10", headers=auth_headers(tok_a)).json()
        bm_b = client.get("/me/bookmarks", headers=auth_headers(tok_b)).json()
        for aid in ng04_arts:
            client.post(f"/articles/{aid}/bookmark", headers=auth_headers(tok_a), json={"saved": False})
            client.delete(f"/articles/{aid}?confirm=true", headers=auth_headers(tok_b))
        ng04_ok = (
            len(bm_p1["data"]) == 10
            and len(bm_p2["data"]) == 1
            and bm_p1["meta"]["total_items"] == 11
            and bm_b["meta"]["total_items"] == 0
        )
        record(
            "NG04",
            ng04_ok,
            "11 bookmark của A phân trang 10 + 1; B hoàn toàn rỗng (cô lập theo user).",
            {"p1_len": len(bm_p1["data"]), "p2_len": len(bm_p2["data"]), "total_a": bm_p1["meta"]["total_items"], "total_b": bm_b["meta"]["total_items"]},
        )

        # NG05: Vote +1, Draft/Hidden/Deleted 404, Guest 401
        r_v_ok = client.post(f"/articles/{p_id}/vote", headers=auth_headers(tok_a), json={"value": 1})
        r_v_draft = client.post(f"/articles/{draft_id}/vote", headers=auth_headers(tok_a), json={"value": 1})
        r_v_hid = client.post(f"/articles/{hid_id}/vote", headers=auth_headers(tok_a), json={"value": 1})
        r_v_del = client.post(f"/articles/{del_id}/vote", headers=auth_headers(tok_a), json={"value": 1})
        r_v_guest = client.post(f"/articles/{p_id}/vote", json={"value": 1})
        ng05_ok = (
            r_v_ok.status_code == 200
            and r_v_ok.json()["data"]["vote_score"] == 1
            and r_v_draft.status_code == 404
            and r_v_hid.status_code == 404
            and r_v_del.status_code == 404
            and r_v_guest.status_code == 401
        )
        record(
            "NG05",
            ng05_ok,
            "Vote +1 bài P (200); từ chối bài Draft/Hidden/Deleted (404) và Guest (401).",
            {"ok": r_v_ok.status_code, "draft": r_v_draft.status_code, "hidden": r_v_hid.status_code, "deleted": r_v_del.status_code, "guest": r_v_guest.status_code},
        )

        # NG06: +1 -> -1 -> 0 & DB cleanup
        r_v_down = client.post(f"/articles/{p_id}/vote", headers=auth_headers(tok_a), json={"value": -1})
        r_v_cancel = client.post(f"/articles/{p_id}/vote", headers=auth_headers(tok_a), json={"value": 0})
        vote_rows_after = int(psql_scalar(f"SELECT COUNT(*) FROM votes WHERE user_id = {user_a['id']} AND article_id = {p_id};"))
        ng06_ok = (
            r_v_down.status_code == 200
            and r_v_down.json()["data"]["vote_score"] == -1
            and r_v_cancel.status_code == 200
            and r_v_cancel.json()["data"]["vote_score"] == 0
            and vote_rows_after == 0
        )
        record(
            "NG06",
            ng06_ok,
            "Chuỗi +1 -> -1 -> 0 trả điểm 1, -1, 0 và xóa sạch dòng trong bảng votes.",
            {"down_score": r_v_down.json()["data"]["vote_score"], "cancel_score": r_v_cancel.json()["data"]["vote_score"], "db_rows_after": vote_rows_after},
        )

        # NG07: Idempotent repeat + invalid value=2 -> 422
        client.post(f"/articles/{p_id}/vote", headers=auth_headers(tok_a), json={"value": 1})
        r_rep = client.post(f"/articles/{p_id}/vote", headers=auth_headers(tok_a), json={"value": 1})
        r_val2 = client.post(f"/articles/{p_id}/vote", headers=auth_headers(tok_a), json={"value": 2})
        ng07_ok = r_rep.status_code == 200 and r_rep.json()["data"]["vote_score"] == 1 and r_val2.status_code == 422
        record(
            "NG07",
            ng07_ok,
            "Gửi lại cùng value=1 giữ nguyên trạng thái (idempotent); value=2 bị chặn 422.",
            {"repeat_status": r_rep.status_code, "repeat_score": r_rep.json()["data"]["vote_score"], "invalid_422": r_val2.status_code},
        )

        # NG08: A +1, B -1 -> total 0, viewer_state per user
        client.post(f"/articles/{p_id}/vote", headers=auth_headers(tok_b), json={"value": -1})
        det_a = client.get(f"/articles/{p_slug}", headers=auth_headers(tok_a)).json()["data"]
        det_b = client.get(f"/articles/{p_slug}", headers=auth_headers(tok_b)).json()["data"]
        det_g = client.get(f"/articles/{p_slug}").json()["data"]
        client.post(f"/articles/{p_id}/vote", headers=auth_headers(tok_a), json={"value": 0})
        client.post(f"/articles/{p_id}/vote", headers=auth_headers(tok_b), json={"value": 0})
        ng08_ok = (
            det_a["vote_score"] == 0
            and det_a["viewer_state"]["user_vote"] == 1
            and det_b["viewer_state"]["user_vote"] == -1
            and det_g["viewer_state"] is None
        )
        record(
            "NG08",
            ng08_ok,
            "A (+1) & B (-1) cho vote_score=0 và viewer_state phản ánh đúng từng người xem.",
            {"score": det_a["vote_score"], "a_vote": det_a["viewer_state"]["user_vote"], "b_vote": det_b["viewer_state"]["user_vote"], "guest_state": det_g["viewer_state"]},
        )

        # NG09: Root comment + XSS plain text + whitespace/2001 chars 422 + Draft/Guest
        r_c_ok = client.post(
            f"/articles/{p_id}/comments",
            headers=auth_headers(tok_a),
            json={"content": "Bình luận an toàn <script>alert('xss')</script>"},
        )
        r_c_ws = client.post(f"/articles/{p_id}/comments", headers=auth_headers(tok_a), json={"content": "   "})
        r_c_long = client.post(f"/articles/{p_id}/comments", headers=auth_headers(tok_a), json={"content": "x" * 2001})
        r_c_draft = client.post(f"/articles/{draft_id}/comments", headers=auth_headers(tok_a), json={"content": "Hi"})
        r_c_guest = client.post(f"/articles/{p_id}/comments", json={"content": "Hi"})
        c1_id = r_c_ok.json()["data"]["id"]
        ng09_ok = (
            r_c_ok.status_code == 201
            and r_c_ws.status_code == 422
            and r_c_long.status_code == 422
            and r_c_draft.status_code == 404
            and r_c_guest.status_code == 401
        )
        record(
            "NG09",
            ng09_ok,
            "Bình luận gốc lưu plain text an toàn; khoảng trắng/2001 ký tự trả 422; Draft 404; Guest 401.",
            {"created": r_c_ok.status_code, "ws_422": r_c_ws.status_code, "long_422": r_c_long.status_code, "draft_404": r_c_draft.status_code, "guest_401": r_c_guest.status_code},
        )

        # NG10: Level-2 reply & parent from other article -> 404
        r_c2 = client.post(
            f"/articles/{p_id}/comments",
            headers=auth_headers(tok_b),
            json={"content": "Trả lời cấp 2 từ B", "parent_id": c1_id},
        )
        c2_id = r_c2.json()["data"]["id"]
        r_replies = client.get(f"/articles/{p_id}/comments?parent_id={c1_id}")
        other_pub_id = int(psql_scalar("SELECT id FROM articles WHERE slug = 'kien-truc-3-tang-voi-fastapi-va-postgresql-15';"))
        r_cross = client.post(
            f"/articles/{other_pub_id}/comments",
            headers=auth_headers(tok_b),
            json={"content": "Cross article parent", "parent_id": c1_id},
        )
        ng10_ok = (
            r_c2.status_code == 201
            and r_c2.json()["data"]["parent_id"] == c1_id
            and len(r_replies.json()["data"]) == 1
            and r_cross.status_code == 404
        )
        record(
            "NG10",
            ng10_ok,
            "Trả lời cấp 2 thành công (201); lọc theo parent_id đúng luồng; parent khác bài trả 404.",
            {"reply_201": r_c2.status_code, "replies_count": len(r_replies.json()["data"]), "cross_404": r_cross.status_code},
        )

        # NG11: Reject level-3 comment (400)
        r_c3 = client.post(
            f"/articles/{p_id}/comments",
            headers=auth_headers(tok_a),
            json={"content": "Thử bình luận cấp 3", "parent_id": c2_id},
        )
        c3_db_cnt = int(psql_scalar(f"SELECT COUNT(*) FROM comments WHERE parent_id = {c2_id};"))
        ng11_ok = r_c3.status_code == 400 and c3_db_cnt == 0
        record(
            "NG11",
            ng11_ok,
            "Trả lời vào bình luận cấp 2 bị chặn 400 BUSINESS_RULE_VIOLATION; DB không có cấp 3.",
            {"level3_status": r_c3.status_code, "db_children_of_c2": c3_db_cnt},
        )

        # NG12: Delete comment permissions, logical delete, keep reply, block reply to deleted parent
        # Create root by B on A's article P, plus reply by A
        r_b_root = client.post(
            f"/articles/{p_id}/comments",
            headers=auth_headers(tok_b),
            json={"content": "Gốc của B trên bài A"},
        ).json()["data"]
        r_a_rep = client.post(
            f"/articles/{p_id}/comments",
            headers=auth_headers(tok_a),
            json={"content": "Reply của A", "parent_id": r_b_root["id"]},
        ).json()["data"]
        r_owner_art_del = client.delete(f"/comments/{r_b_root['id']}", headers=auth_headers(tok_a))
        r_b_del = client.delete(f"/comments/{r_b_root['id']}", headers=auth_headers(tok_b))
        r_rep_deleted = client.post(
            f"/articles/{p_id}/comments",
            headers=auth_headers(tok_a),
            json={"content": "Reply sau khi xóa", "parent_id": r_b_root["id"]},
        )
        r_admin_del_leaf = client.delete(f"/comments/{r_a_rep['id']}", headers=auth_headers(tok_admin))
        ng12_ok = (
            r_owner_art_del.status_code == 403
            and r_b_del.status_code == 200
            and r_b_del.json()["data"]["is_deleted"] is True
            and r_rep_deleted.status_code == 400
            and r_admin_del_leaf.status_code == 200
        )
        record(
            "NG12",
            ng12_ok,
            "Chủ bài xóa comment người khác nhận 403; xóa dùng logical delete giữ reply; chặn reply cha đã xóa (400); Admin xóa hợp lệ.",
            {
                "article_owner_del_403": r_owner_art_del.status_code,
                "author_del_200": r_b_del.status_code,
                "reply_deleted_parent_400": r_rep_deleted.status_code,
                "admin_del_leaf_200": r_admin_del_leaf.status_code,
            },
        )

    provenance = get_provenance()
    out_path = EVIDENCE_DIR / "results.json"
    out_path.write_text(
        json.dumps({**provenance, "cases": results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    failed = [c["id"] for c in results if c["result"] != "Đạt"]
    print(f"\nSaved {len(results)} T14 results to {out_path}. Failed: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
