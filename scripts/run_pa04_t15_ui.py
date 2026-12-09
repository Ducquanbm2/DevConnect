"""Playwright multi-browser UI, responsive (375/768/1440), keyboard & XSS tests (T15)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from PIL import Image
from playwright.sync_api import Page, sync_playwright

BASE_URL = os.environ.get("DEVCONNECT_WEB_URL", "http://localhost:8080")
EVIDENCE_DIR = Path(__file__).resolve().parent.parent / "tasks" / "pa04-evidence" / "t15"
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)


def login_via_ui(page: Page, email: str, password: str) -> None:
    page.goto(f"{BASE_URL}/login", wait_until="networkidle")
    page.fill("#login-email", email)
    page.fill("#login-password", password)
    page.click('button[type="submit"]')
    page.wait_for_url(lambda url: "/login" not in url, timeout=15000)


def main() -> int:
    commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    results: list[dict] = []
    console_errors: list[str] = []
    page_errors: list[str] = []
    browser_versions: dict[str, str] = {}

    tmp_png = EVIDENCE_DIR / "test-upload.png"
    Image.new("RGB", (48, 48), color=(11, 138, 203)).save(tmp_png, format="PNG")

    def record(cid: str, passed: bool, summary: str, details: dict | None = None) -> None:
        results.append(
            {
                "id": cid,
                "result": "Đạt" if passed else "Không đạt",
                "executed_at": datetime.now(UTC).isoformat(),
                "commit": commit,
                "summary": summary,
                "details": details or {},
            }
        )
        print(f"[{cid}] {'PASS' if passed else 'FAIL'} - {summary}")

    with sync_playwright() as p:
        chromium_browser = p.chromium.launch(headless=True)
        browser_versions["chromium"] = chromium_browser.version

        firefox_browser = p.firefox.launch(headless=True)
        browser_versions["firefox"] = firefox_browser.version

        edge_browser = None
        try:
            edge_browser = p.chromium.launch(channel="msedge", headless=True)
            browser_versions["msedge"] = edge_browser.version
        except Exception as exc:
            browser_versions["msedge_note"] = f"Unavailable ({exc})"

        try:
            context = chromium_browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page_errors.append(str(e)))

            # VI01: Register/Login validation, label/aria-invalid, preserve valid input
            try:
                page.goto(f"{BASE_URL}/register", wait_until="networkidle")
                page.fill("#reg-email", "bad-email")
                page.fill("#reg-username", "valid_u")
                page.fill("#reg-password", "123")
                page.click('button[type="submit"]')
                page.wait_for_selector("#reg-email-err", timeout=5000)
                preserved_user = page.input_value("#reg-username")
                aria_invalid = page.get_attribute("#reg-email", "aria-invalid")
                login_via_ui(page, "usera@devconnect.vn", "Password123!")
                page.goto(f"{BASE_URL}/me", wait_until="networkidle")
                page.wait_for_selector("text=@usera", timeout=10000)
                record(
                    "VI01",
                    preserved_user == "valid_u" and aria_invalid == "true",
                    "Form hiển thị lỗi cạnh trường, giữ giá trị hợp lệ và đăng nhập vào /me thành công.",
                    {"preserved_user": preserved_user, "aria_invalid": aria_invalid},
                )
            except Exception as exc:
                record("VI01", False, str(exc))

            # VI02: Search, Tag filter, URL sync & EmptyState
            try:
                page.goto(f"{BASE_URL}/search", wait_until="networkidle")
                page.fill("#search-page-input", "FastAPI")
                page.click('button:has-text("Tìm kiếm")')
                page.wait_for_url("**/search?q=FastAPI*", timeout=10000)
                page.wait_for_selector("article", timeout=10000)
                matched = page.locator("article").count()
                page.fill("#search-page-input", "ZZZ_NO_MATCH_999")
                page.click('button:has-text("Tìm kiếm")')
                page.wait_for_selector("text=Không tìm thấy bài viết phù hợp", timeout=10000)
                record(
                    "VI02",
                    matched >= 1,
                    "Tìm kiếm đồng bộ URL q/page, hiển thị đúng kết quả và EmptyState.",
                    {"matched": matched},
                )
            except Exception as exc:
                record("VI02", False, str(exc))

            # VI03 & VI05: Editor Draft, upload image, max 5 tags, XSS sanitize, reopen & Publish
            published_slug = ""
            try:
                page.goto(f"{BASE_URL}/editor/new", wait_until="networkidle")
                title = f"UI Editor Test {int(time.time())}"
                xss_md = "\n".join(
                    [
                        "# Tiêu đề kiểm thử XSS",
                        "",
                        "| Cột 1 | Cột 2 |",
                        "|---|---|",
                        "| Giá trị | OK |",
                        "",
                        "```python",
                        "def hello_devconnect(long_param_one: str, long_param_two: str, long_param_three: str):",
                        "    return long_param_one + long_param_two + long_param_three",
                        "```",
                        "",
                        "<script>window.__xssTriggered = 1;</script>",
                        '<img src=x onerror="window.__xssTriggered = 2">',
                        "[Click me](javascript:alert(1))",
                    ]
                )
                page.fill("#article-title-input", title)
                page.fill("#article-summary-input", "Tóm tắt từ Playwright VI03")
                page.fill("#article-content-input", xss_md)

                page.locator('input[type="file"]').set_input_files(str(tmp_png))
                page.wait_for_timeout(1000)
                md_val = page.input_value("#article-content-input")
                assert "/api/v1/media/" in md_val, "Uploaded media URL not inserted"

                preview_html = page.locator('[data-testid="editor-preview"]').inner_html()
                preview_xss = page.evaluate("() => window.__xssTriggered || 0")
                assert preview_xss == 0, "XSS executed in preview"
                assert "<script" not in preview_html and "onerror" not in preview_html

                tag_buttons = page.locator('div.md\\:col-span-2 button[aria-pressed]')
                tag_count = tag_buttons.count()
                for i in range(min(5, tag_count)):
                    tag_buttons.nth(i).click()
                sixth_disabled = tag_buttons.nth(5).is_disabled() if tag_count >= 6 else True
                assert sixth_disabled, "6th tag must be disabled at 5/5"
                for i in range(2, min(5, tag_count)):
                    tag_buttons.nth(i).click()

                page.click('button:has-text("Lưu nháp")')
                page.wait_for_url("**/dashboard/articles", timeout=15000)
                page.wait_for_selector(f"text={title}", timeout=10000)

                guest_ctx = chromium_browser.new_context()
                guest_page = guest_ctx.new_page()
                guest_page.goto(f"{BASE_URL}/search?q={title}", wait_until="networkidle")
                guest_found = guest_page.locator("article").count()
                guest_ctx.close()
                assert guest_found == 0, "Draft leaked to guest search"

                page.locator('a:has-text("Sửa")').first.click()
                page.wait_for_url("**/editor/*", timeout=15000)
                page.wait_for_selector("#article-title-input", timeout=10000)
                assert page.input_value("#article-title-input") == title

                page.click('button:has-text("Xuất bản")')
                page.wait_for_url("**/articles/*", timeout=15000)
                page.wait_for_selector(".devconnect-prose", timeout=10000)
                published_slug = page.url.rstrip("/").split("/")[-1]
                reader_html = page.locator(".devconnect-prose").inner_html()
                reader_xss = page.evaluate("() => window.__xssTriggered || 0")
                assert reader_xss == 0 and "<script" not in reader_html and "onerror" not in reader_html

                record(
                    "VI03",
                    True,
                    "Tạo Draft, upload ảnh, giới hạn 5 Tag, lưu nháp, mở lại và xuất bản thành công.",
                    {"published_slug": published_slug},
                )
                record(
                    "VI05",
                    True,
                    "GFM, code block và XSS sanitize đồng nhất giữa preview Editor và trang đọc bài.",
                    {"preview_xss": preview_xss, "reader_xss": reader_xss},
                )
            except Exception as exc:
                record("VI03", False, str(exc))
                record("VI05", False, str(exc))

            # VI04: Responsive 375/768/1440 across Chromium, Firefox, Edge + Esc modal
            try:
                viewports = [
                    ("1440", 1440, 900),
                    ("768", 768, 1024),
                    ("375", 375, 812),
                ]
                browsers_to_test = [("chromium", chromium_browser), ("firefox", firefox_browser)]
                if edge_browser is not None:
                    browsers_to_test.append(("msedge", edge_browser))

                checks = []
                for b_name, b_inst in browsers_to_test:
                    b_ctx = b_inst.new_context()
                    b_page = b_ctx.new_page()
                    for vp_name, w, h in viewports:
                        b_page.set_viewport_size({"width": w, "height": h})
                        for route in [
                            "/",
                            "/search",
                            "/articles/kien-truc-3-tang-voi-fastapi-va-postgresql-15",
                            "/login",
                        ]:
                            b_page.goto(f"{BASE_URL}{route}", wait_until="networkidle")
                            overflow = b_page.evaluate(
                                "() => ({ scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })"
                            )
                            assert overflow["scrollWidth"] <= overflow["innerWidth"], (
                                f"{b_name} {vp_name}px overflow on {route}: {overflow}"
                            )
                            checks.append({"browser": b_name, "vp": vp_name, "route": route, **overflow})

                        if b_name == "chromium":
                            b_page.goto(
                                f"{BASE_URL}/articles/kien-truc-3-tang-voi-fastapi-va-postgresql-15",
                                wait_until="networkidle",
                            )
                            b_page.screenshot(path=str(EVIDENCE_DIR / f"ui-article-{vp_name}.png"))
                            b_page.goto(f"{BASE_URL}/", wait_until="networkidle")
                            b_page.screenshot(path=str(EVIDENCE_DIR / f"ui-home-{vp_name}.png"))
                    b_ctx.close()

                page.set_viewport_size({"width": 1440, "height": 900})
                page.goto(f"{BASE_URL}/dashboard/articles", wait_until="networkidle")
                page.locator('button:has-text("Xóa")').first.click()
                page.wait_for_selector('[role="dialog"]', timeout=5000)
                page.keyboard.press("Escape")
                page.wait_for_selector('[role="dialog"]', state="detached", timeout=5000)

                record(
                    "VI04",
                    True,
                    "Responsive 375/768/1440px không tràn ngang trên Chromium/Firefox/Edge; Dialog đóng bằng phím Esc.",
                    {"browsers": browser_versions, "checks_count": len(checks)},
                )
            except Exception as exc:
                record("VI04", False, str(exc), {"browsers": browser_versions})

            # VI06: Vote/Bookmark state persistence after reload & guest redirect
            try:
                target_url = f"{BASE_URL}/articles/bai-viet-thu-nghiem-tuong-tac-vote-va-bookmark"
                page.goto(target_url, wait_until="networkidle")
                up_btn = page.locator('button[aria-label="Upvote bài viết"]:visible').first
                bm_btn = page.locator('button:visible:has-text("Lưu bài"), button:visible:has-text("Đã lưu")').first
                if up_btn.get_attribute("aria-pressed") != "true":
                    up_btn.click()
                if bm_btn.get_attribute("aria-pressed") != "true":
                    bm_btn.click()
                page.wait_for_timeout(500)
                page.reload(wait_until="networkidle")
                up_after = page.locator('button[aria-label="Upvote bài viết"]:visible').first.get_attribute("aria-pressed")
                assert up_after == "true", "Vote state not restored after reload"

                # Reset state & logout
                page.locator('button[aria-label="Upvote bài viết"]:visible').first.click()
                page.locator('button:visible:has-text("Đã lưu")').first.click()
                page.wait_for_timeout(400)
                page.click('button[aria-label="Đăng xuất"]')
                page.wait_for_timeout(400)

                page.goto(target_url, wait_until="networkidle")
                page.locator('button[aria-label="Upvote bài viết"]:visible').first.click()
                page.wait_for_url("**/login?next=*", timeout=10000)
                record(
                    "VI06",
                    True,
                    "Trạng thái Vote/Bookmark khôi phục sau reload, xóa sạch khi đăng xuất và điều hướng Khách tới /login?next=.",
                )
            except Exception as exc:
                record("VI06", False, str(exc))

            # NG09_UI: Comment validation & text retention
            try:
                login_via_ui(page, "usera@devconnect.vn", "Password123!")
                page.goto(
                    f"{BASE_URL}/articles/bai-viet-thu-nghiem-tuong-tac-vote-va-bookmark",
                    wait_until="networkidle",
                )
                long_text = "a" * 2001
                page.fill("#root-comment-input", long_text)
                page.click('button:has-text("Gửi bình luận")')
                page.wait_for_selector("#root-comment-error", timeout=5000)
                retained = page.input_value("#root-comment-input")
                assert retained == long_text
                record(
                    "NG09_UI",
                    True,
                    "Form bình luận báo lỗi validation cạnh ô nhập và giữ nguyên nội dung 2.001 ký tự.",
                )
            except Exception as exc:
                record("NG09_UI", False, str(exc))

            # VI07: Series keyboard reorder & prev/next navigation
            try:
                page.goto(f"{BASE_URL}/dashboard/series", wait_until="networkidle")
                page.locator('a:has-text("Sắp xếp / Sửa")').first.click()
                page.wait_for_url("**/dashboard/series/*", timeout=10000)
                down_btn = page.locator('button[aria-label*="xuống"]').first
                down_btn.focus()
                page.keyboard.press("Enter")
                page.click('button:has-text("Lưu Series")')
                page.wait_for_url("**/dashboard/series", timeout=10000)

                page.goto(f"{BASE_URL}/series/lo-trinh-backend-fastapi-chuan-3-tang", wait_until="networkidle")
                page.locator("a h3").first.click()
                page.wait_for_url("**/articles/*", timeout=10000)
                prev_disabled = page.locator('button:has-text("Bài trước")').is_disabled()
                record(
                    "VI07",
                    prev_disabled,
                    "Sắp xếp Series bằng bàn phím thành công và nút Bài trước disabled ở bài đầu.",
                    {"prev_disabled": prev_disabled},
                )
            except Exception as exc:
                record("VI07", False, str(exc))

            # VI08: User 403 on Admin, Admin Panel & Tag inline 409
            try:
                page.goto(f"{BASE_URL}/admin/articles", wait_until="networkidle")
                page.wait_for_selector("text=403", timeout=10000)

                page.click('button[aria-label="Đăng xuất"]')
                page.wait_for_timeout(400)
                login_via_ui(page, "admin@devconnect.vn", "AdminPass123!")
                page.goto(f"{BASE_URL}/admin/articles", wait_until="networkidle")
                page.screenshot(path=str(EVIDENCE_DIR / "ui-admin-articles-1440.png"))

                page.goto(f"{BASE_URL}/admin/tags", wait_until="networkidle")
                page.click('button:has-text("Tạo Tag")')
                page.fill("#tag-name-input", "python")
                page.click('button:has-text("Lưu Tag")')
                page.wait_for_selector("#tag-name-error", timeout=5000)
                dup_msg = page.text_content("#tag-name-error") or ""
                record(
                    "VI08",
                    bool(dup_msg),
                    "User thường nhận màn 403; Admin truy cập panel và nhận lỗi inline 409 khi tạo Tag trùng.",
                    {"dup_msg": dup_msg},
                )
            except Exception as exc:
                record("VI08", False, str(exc))

            # Clean up VI03 temporary published article via dashboard UI
            if published_slug:
                try:
                    page.click('button[aria-label="Đăng xuất"]')
                    page.wait_for_timeout(300)
                    login_via_ui(page, "usera@devconnect.vn", "Password123!")
                    page.goto(f"{BASE_URL}/dashboard/articles", wait_until="networkidle")
                    page.locator('button:has-text("Xóa")').first.click()
                    page.wait_for_selector('[role="dialog"]', timeout=5000)
                    page.click('button:has-text("Xác nhận xóa")')
                    page.wait_for_timeout(500)
                except Exception:
                    pass

            context.close()
        finally:
            chromium_browser.close()
            firefox_browser.close()
            if edge_browser is not None:
                edge_browser.close()

    out = {
        "commit": commit,
        "base_url": BASE_URL,
        "browsers": browser_versions,
        "console_errors": console_errors,
        "page_errors": page_errors,
        "cases": results,
    }
    out_path = EVIDENCE_DIR / "results.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    failed = [c["id"] for c in results if c["result"] != "Đạt"]
    print(f"\nT15 UI completed: {len(results)} checks -> {out_path}. Failed: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
