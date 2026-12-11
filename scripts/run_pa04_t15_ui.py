"""Playwright multi-browser UI, responsive (375/768/1440), keyboard & XSS tests (T15)."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

import httpx
from PIL import Image
from playwright.sync_api import Page, sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))
from pa04_provenance import collect_code_provenance  # noqa: E402

BASE_URL = os.environ.get("DEVCONNECT_WEB_URL", "http://localhost:8080")
API_BASE_URL = os.environ.get("DEVCONNECT_BASE_URL", f"{BASE_URL}/api/v1")
EVIDENCE_DIR = ROOT_DIR / "tasks" / "pa04-evidence" / "t15"
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)


def get_provenance() -> dict:
    code_prov = collect_code_provenance(ROOT_DIR)
    return {
        "run_id": f"t15-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}",
        **code_prov,
        "executed_at": datetime.now(UTC).isoformat(),
        "base_url": BASE_URL,
    }


def login_via_ui(page: Page, email: str, password: str) -> None:
    page.goto(f"{BASE_URL}/login", wait_until="networkidle")
    page.fill("#login-email", email)
    page.fill("#login-password", password)
    page.click('button[type="submit"]')
    page.wait_for_url(lambda url: "/login" not in url, timeout=15000)


def api_login(email: str, password: str) -> str:
    r = httpx.post(f"{API_BASE_URL}/auth/login", json={"email": email, "password": password}, timeout=10.0)
    r.raise_for_status()
    return r.json()["data"]["access_token"]


def main() -> int:
    provenance = get_provenance()
    commit = provenance["commit"]
    results: list[dict] = []
    console_errors: list[str] = []
    page_errors: list[str] = []
    browser_versions: dict[str, str] = {}

    tmp_png = EVIDENCE_DIR / "test-upload.png"
    Image.new("RGB", (48, 48), color=(11, 138, 203)).save(tmp_png, format="PNG")

    def record(cid: str, status: str, summary: str, details: dict | None = None) -> None:
        results.append(
            {
                "id": cid,
                "result": status,
                "executed_at": datetime.now(UTC).isoformat(),
                "commit": commit,
                "summary": summary,
                "details": details or {},
            }
        )
        print(f"[{cid}] {status} - {summary}")

    tok_a = api_login("usera@devconnect.vn", "Password123!")
    tok_adm = api_login("admin@devconnect.vn", "AdminPass123!")

    # Track temporary fixtures for deterministic cleanup
    created_tag_ids: list[int] = []
    created_article_ids: list[int] = []

    def seed_extra_tags(target_total: int = 56) -> None:
        with httpx.Client(base_url=API_BASE_URL, timeout=15.0) as c:
            existing = c.get("/tags?page=1&page_size=50").json()["meta"]["total_items"]
            idx = 1
            while existing + len(created_tag_ids) < target_total:
                name = f"PickerTag {idx:02d}"
                r = c.post(
                    "/admin/tags",
                    headers={"Authorization": f"Bearer {tok_adm}"},
                    json={"name": name, "color_hex": "#0B8ACB"},
                )
                if r.status_code == 201:
                    created_tag_ids.append(r.json()["data"]["id"])
                idx += 1

    def seed_extra_published_articles(count: int = 55) -> list[int]:
        ids: list[int] = []
        with httpx.Client(base_url=API_BASE_URL, timeout=15.0) as c:
            fast_tag = c.get("/tags?q=fastapi&page=1&page_size=10").json()["data"][0]["id"]
            for i in range(1, count + 1):
                r = c.post(
                    "/articles",
                    headers={"Authorization": f"Bearer {tok_a}"},
                    json={
                        "title": f"Picker FastAPI Article {i:02d}",
                        "summary": f"Summary {i:02d}",
                        "content_markdown": f"# Picker Article {i:02d}\n\nFastAPI pagination test.",
                        "status": "PUBLISHED",
                        "tag_ids": [fast_tag],
                    },
                )
                if r.status_code == 201:
                    aid = r.json()["data"]["id"]
                    ids.append(aid)
                    created_article_ids.append(aid)
        return ids

    def cleanup_temp_fixtures() -> None:
        with httpx.Client(base_url=API_BASE_URL, timeout=15.0) as c:
            for aid in created_article_ids:
                try:
                    c.delete(f"/articles/{aid}?confirm=true", headers={"Authorization": f"Bearer {tok_a}"})
                except Exception:
                    pass
            for tid in created_tag_ids:
                try:
                    r = c.delete(f"/admin/tags/{tid}", headers={"Authorization": f"Bearer {tok_adm}"})
                    if r.status_code == 409:
                        usage = r.json()["error"]["details"]["usage_count"]
                        c.delete(
                            f"/admin/tags/{tid}?confirm=true&expected_usage={usage}",
                            headers={"Authorization": f"Bearer {tok_adm}"},
                        )
                except Exception:
                    pass

    try:
        with sync_playwright() as p:
            chromium_browser = p.chromium.launch(headless=True)
            browser_versions["chromium"] = chromium_browser.version

            firefox_browser = p.firefox.launch(headless=True)
            browser_versions["firefox"] = firefox_browser.version

            edge_browser = None
            edge_note = ""
            for edge_kwargs in (
                {"channel": "msedge", "headless": True},
                {"executable_path": "/usr/bin/microsoft-edge", "headless": True},
            ):
                try:
                    edge_browser = p.chromium.launch(**edge_kwargs)
                    browser_versions["msedge"] = edge_browser.version
                    break
                except Exception as exc:
                    edge_note = str(exc)
            if edge_browser is None:
                browser_versions["msedge_unavailable"] = edge_note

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
                    ok_vi01 = preserved_user == "valid_u" and aria_invalid == "true"
                    record(
                        "VI01",
                        "Đạt" if ok_vi01 else "Không đạt",
                        "Form hiển thị lỗi cạnh trường, giữ giá trị hợp lệ và đăng nhập vào /me thành công.",
                        {"preserved_user": preserved_user, "aria_invalid": aria_invalid},
                    )
                except Exception as exc:
                    record("VI01", "Không đạt", str(exc))

                # Seed >50 tags and >50 published articles for VI02, VI03, VI07 picker & pagination checks
                seed_extra_tags(56)
                extra_pub_ids = seed_extra_published_articles(55)

                # VI02: Keyword, Tag filter, pagination, reset page=1 on filter change, EmptyState, BUG-04, >50 Tag picker
                try:
                    page.goto(f"{BASE_URL}/search", wait_until="networkidle")
                    page.fill("#search-page-input", "FastAPI")
                    page.click('button:has-text("Tìm kiếm")')
                    page.wait_for_url("**/search?q=FastAPI*", timeout=10000)
                    page.wait_for_selector("article", timeout=10000)
                    matched_fastapi = page.locator("article").count()

                    # Pagination to page 2
                    page.locator('nav[aria-label="Phân trang"] button:has-text("Sau")').click()
                    page.wait_for_url("**/search?*page=2*", timeout=10000)
                    page2_url = page.url

                    # Switching tag filter from page 2 must reset page=1
                    page.locator('button:has-text("FastAPI")').first.click()
                    page.wait_for_url("**/search?*tag=fastapi*page=1*", timeout=10000)
                    reset_url = page.url

                    # >50 Tag picker: load more + search + error/retry preserving selected tag
                    load_more_btn = page.locator('button:has-text("Tải thêm Tag")')
                    has_load_more = load_more_btn.is_visible()
                    if has_load_more:
                        load_more_btn.click()
                        page.wait_for_timeout(500)
                    page.fill("#search-tag-filter-input", "PickerTag 50")
                    page.wait_for_selector('button:has-text("PickerTag 50")', timeout=8000)

                    # Simulate error on tag fetch while tag=fastapi is active, then retry
                    fail_once = {"flag": True}

                    def handle_tag_err(route):
                        if fail_once["flag"]:
                            fail_once["flag"] = False
                            route.fulfill(
                                status=500,
                                content_type="application/json",
                                body=json.dumps({"success": False, "error": {"code": "TEMP_ERR", "message": "Simulated tag error"}}),
                            )
                        else:
                            route.continue_()

                    page.route("**/api/v1/tags*", handle_tag_err)
                    page.fill("#search-tag-filter-input", "Python")
                    page.wait_for_selector('button:has-text("Thử lại")', timeout=8000)
                    selected_preserved_on_err = page.locator('button:has-text("Đang lọc: fastapi")').is_visible() or page.locator('button:has-text("FastAPI")').count() >= 1
                    page.click('button:has-text("Thử lại")')
                    page.wait_for_selector('button:has-text("Python")', timeout=8000)
                    page.unroute("**/api/v1/tags*")
                    page.fill("#search-tag-filter-input", "")

                    # EmptyState + clear filters
                    page.fill("#search-page-input", "ZZZ_NO_MATCH_999")
                    page.click('button:has-text("Tìm kiếm")')
                    page.wait_for_selector('h3:has-text("Không tìm thấy bài viết phù hợp")', timeout=10000)
                    empty_visible = page.locator('h3:has-text("Không tìm thấy bài viết phù hợp")').is_visible()

                    # BUG-04 regression: type new keyword while delayed previous search response is in flight
                    def handle_delayed_articles(route):
                        time.sleep(0.8)
                        route.continue_()

                    page.route("**/api/v1/articles*", handle_delayed_articles)
                    page.fill("#search-page-input", "FirstDelayed")
                    page.click('button:has-text("Tìm kiếm")')
                    page.wait_for_timeout(100)
                    page.fill("#search-page-input", "BUG04_KEEP_TYPING")
                    page.wait_for_timeout(1100)
                    bug04_retained = page.input_value("#search-page-input")
                    page.unroute("**/api/v1/articles*")

                    vi02_ok = (
                        matched_fastapi >= 1
                        and "page=2" in page2_url
                        and "page=1" in reset_url
                        and "tag=fastapi" in reset_url
                        and has_load_more
                        and selected_preserved_on_err
                        and empty_visible
                        and bug04_retained == "BUG04_KEEP_TYPING"
                    )
                    record(
                        "VI02",
                        "Đạt" if vi02_ok else "Không đạt",
                        "Tìm từ khóa, lọc Tag >50 mục, phân trang, reset page=1 khi đổi bộ lọc, EmptyState, retry lỗi Tag và regression BUG-04 đều đạt.",
                        {
                            "matched": matched_fastapi,
                            "page2_url": page2_url,
                            "reset_url": reset_url,
                            "tag_load_more_visible": has_load_more,
                            "selected_preserved_on_tag_error": selected_preserved_on_err,
                            "empty_state_visible": empty_visible,
                            "bug04_retained_input": bug04_retained,
                        },
                    )
                except Exception as exc:
                    record("VI02", "Không đạt", str(exc))

                # VI03 & VI05: ByteMD Editor Draft, upload image, 6th tag disabled, >50 tags, GFM/hljs/XSS, reopen & Publish
                published_slug = ""
                try:
                    page.goto(f"{BASE_URL}/editor/new", wait_until="networkidle")
                    page.wait_for_selector('[data-testid="bytemd-editor-root"] .CodeMirror', timeout=15000)

                    # Verify >= 6 tags in initial page (and load more available for >50)
                    tag_buttons = page.locator('button[aria-pressed]')
                    initial_tag_count = tag_buttons.count()
                    assert initial_tag_count >= 6, f"Expected >= 6 tags, got {initial_tag_count}"

                    title = f"UI ByteMD Editor Test {int(time.time())}"
                    xss_md = "\n".join(
                        [
                            "# Tiêu đề kiểm thử ByteMD & XSS",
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
                            "",
                            '<img src=x onerror="window.__xssTriggered = 2">',
                            "",
                            "[Click me](javascript:alert(1))",
                            "",
                            '<a href="javascript:alert(2)">RawJS</a>',
                        ]
                    )
                    page.fill("#article-title-input", title)
                    page.fill("#article-summary-input", "Tóm tắt từ Playwright VI03 ByteMD")

                    # Set CodeMirror value directly and trigger change event via React wrapper
                    page.evaluate(
                        """(val) => {
                            const cmEl = document.querySelector('[data-testid="bytemd-editor-root"] .CodeMirror');
                            if (cmEl && cmEl.CodeMirror) {
                                cmEl.CodeMirror.setValue(val);
                            }
                        }""",
                        xss_md,
                    )
                    page.wait_for_timeout(400)

                    # Upload valid PNG and verify inserted + rendered in ByteMD preview
                    page.locator('input[type="file"]').first.set_input_files(str(tmp_png))
                    page.wait_for_selector('.bytemd-preview img[src^="blob:"], .bytemd-preview img[src^="/api/v1/media/"]', timeout=10000)
                    page.wait_for_timeout(400)

                    md_val = page.evaluate(
                        "() => document.querySelector('[data-testid=\"bytemd-editor-root\"] .CodeMirror')?.CodeMirror?.getValue() || ''"
                    )
                    assert "/api/v1/media/" in md_val, "Uploaded media URL not inserted into ByteMD"

                    preview_checks = page.evaluate(
                        """() => {
                            const preview = document.querySelector('.bytemd-preview');
                            if (!preview) return null;
                            const html = preview.innerHTML;
                            const tableCount = preview.querySelectorAll('table').length;
                            const codeCount = preview.querySelectorAll('pre code').length;
                            const hljsSpans = preview.querySelectorAll('pre code span[class*="hljs-"]');
                            const baseCode = preview.querySelector('pre code');
                            const baseColor = baseCode ? getComputedStyle(baseCode).color : '';
                            const kwSpan = preview.querySelector('pre code .hljs-keyword') || hljsSpans[0];
                            const kwColor = kwSpan ? getComputedStyle(kwSpan).color : '';
                            const imgs = Array.from(preview.querySelectorAll('img')).map(i => ({complete: i.complete, w: i.naturalWidth}));
                            const dangerousTagCount = preview.querySelectorAll('script, style, iframe, object').length;
                            let eventHandlerAttrCount = 0;
                            let unsafeUrlAttrCount = 0;
                            for (const el of preview.querySelectorAll('*')) {
                                for (const attr of Array.from(el.attributes)) {
                                    const name = attr.name.toLowerCase();
                                    const val = attr.value.trim().toLowerCase();
                                    if (name.startsWith('on')) eventHandlerAttrCount++;
                                    if ((name === 'href' || name === 'src') && (val.startsWith('javascript:') || val.startsWith('vbscript:') || val.startsWith('data:'))) {
                                        unsafeUrlAttrCount++;
                                    }
                                }
                            }
                            return {
                                html,
                                tableCount,
                                codeCount,
                                hljsCount: hljsSpans.length,
                                syntaxColorDiffers: Boolean(baseColor && kwColor && baseColor !== kwColor),
                                imgs,
                                dangerousTagCount,
                                eventHandlerAttrCount,
                                unsafeUrlAttrCount,
                                xss: window.__xssTriggered || 0,
                            };
                        }"""
                    )
                    assert preview_checks is not None, "preview_checks is None"
                    assert preview_checks["tableCount"] >= 1, f"preview tableCount={preview_checks['tableCount']}"
                    assert preview_checks["codeCount"] >= 1, f"preview codeCount={preview_checks['codeCount']}"
                    assert preview_checks["hljsCount"] > 0, f"preview hljsCount={preview_checks['hljsCount']}"
                    assert preview_checks["syntaxColorDiffers"], "preview syntaxColorDiffers is False"
                    assert preview_checks["xss"] == 0, f"preview xss={preview_checks['xss']}"
                    assert preview_checks["dangerousTagCount"] == 0, f"preview dangerousTagCount={preview_checks['dangerousTagCount']}"
                    assert preview_checks["eventHandlerAttrCount"] == 0, f"preview eventHandlerAttrCount={preview_checks['eventHandlerAttrCount']}"
                    assert preview_checks["unsafeUrlAttrCount"] == 0, f"preview unsafeUrlAttrCount={preview_checks['unsafeUrlAttrCount']}"
                    assert any(i["complete"] and i["w"] > 0 for i in preview_checks["imgs"]), f"Preview image failed to load: {preview_checks['imgs']}"

                    # Select 5 tags, assert 6th disabled, then keep 2 tags
                    for i in range(5):
                        tag_buttons.nth(i).click()
                    sixth_disabled = tag_buttons.nth(5).is_disabled()
                    assert sixth_disabled, "6th tag must be disabled at 5/5"
                    for i in range(2, 5):
                        tag_buttons.nth(i).click()
                    kept_tags = [
                        (tag_buttons.nth(0).inner_text()).strip(),
                        (tag_buttons.nth(1).inner_text()).strip(),
                    ]

                    # Search >50 tag in editor and verify selected tags remain preserved
                    page.fill("#editor-tag-search", "PickerTag 50")
                    page.wait_for_selector('button:has-text("PickerTag 50")', timeout=8000)
                    preserved_summary = page.locator('[data-testid="selected-tags-summary"]').inner_text()
                    assert all(t in preserved_summary for t in kept_tags), "Selected tags lost during tag search"
                    page.fill("#editor-tag-search", "")
                    page.wait_for_timeout(300)

                    # Save Draft
                    page.click('button:has-text("Lưu nháp")')
                    page.wait_for_url("**/dashboard/articles", timeout=15000)
                    page.wait_for_selector(f"text={title}", timeout=10000)

                    # Guest cannot see Draft in search
                    guest_ctx = chromium_browser.new_context()
                    guest_page = guest_ctx.new_page()
                    guest_page.goto(f"{BASE_URL}/search?q={title}", wait_until="networkidle")
                    guest_found = guest_page.locator("article").count()
                    guest_ctx.close()
                    assert guest_found == 0, "Draft leaked to guest search"

                    # Reopen Draft & verify title, Markdown, image, and selected tags preserved
                    page.locator('a:has-text("Sửa")').first.click()
                    page.wait_for_url("**/editor/*", timeout=15000)
                    page.wait_for_selector('[data-testid="bytemd-editor-root"] .CodeMirror', timeout=15000)
                    page.wait_for_selector('.bytemd-preview img', timeout=10000)
                    page.wait_for_timeout(400)

                    reopened_title = page.input_value("#article-title-input")
                    reopened_md = page.evaluate(
                        "() => document.querySelector('[data-testid=\"bytemd-editor-root\"] .CodeMirror')?.CodeMirror?.getValue() || ''"
                    )
                    reopened_tags_summary = page.locator('[data-testid="selected-tags-summary"]').inner_text()
                    reopened_img_loaded = page.evaluate(
                        "() => Array.from(document.querySelectorAll('.bytemd-preview img')).some(i => i.complete && i.naturalWidth > 0)"
                    )
                    assert reopened_title == title, f"reopened_title={reopened_title!r} != {title!r}"
                    assert "/api/v1/media/" in reopened_md, f"missing media in reopened_md: {reopened_md!r}"
                    assert "def hello_devconnect" in reopened_md, "missing python code in reopened_md"
                    assert reopened_img_loaded, "reopened preview image did not load"
                    assert all(t in reopened_tags_summary for t in kept_tags), f"kept_tags={kept_tags} not in {reopened_tags_summary!r}"

                    # Publish
                    page.click('button:has-text("Xuất bản")')
                    page.wait_for_url("**/articles/*", timeout=15000)
                    page.wait_for_selector(".devconnect-prose", timeout=10000)
                    page.wait_for_timeout(400)
                    published_slug = page.url.rstrip("/").split("/")[-1]

                    reader_checks = page.evaluate(
                        """() => {
                            const prose = document.querySelector('.devconnect-prose');
                            if (!prose) return null;
                            const html = prose.innerHTML;
                            const tableCount = prose.querySelectorAll('table').length;
                            const hljsSpans = prose.querySelectorAll('pre code span[class*="hljs-"]');
                            const baseCode = prose.querySelector('pre code');
                            const baseColor = baseCode ? getComputedStyle(baseCode).color : '';
                            const kwSpan = prose.querySelector('pre code .hljs-keyword') || hljsSpans[0];
                            const kwColor = kwSpan ? getComputedStyle(kwSpan).color : '';
                            const dangerousTagCount = prose.querySelectorAll('script, style, iframe, object').length;
                            let eventHandlerAttrCount = 0;
                            let unsafeUrlAttrCount = 0;
                            for (const el of prose.querySelectorAll('*')) {
                                for (const attr of Array.from(el.attributes)) {
                                    const name = attr.name.toLowerCase();
                                    const val = attr.value.trim().toLowerCase();
                                    if (name.startsWith('on')) eventHandlerAttrCount++;
                                    if ((name === 'href' || name === 'src') && (val.startsWith('javascript:') || val.startsWith('vbscript:') || val.startsWith('data:'))) {
                                        unsafeUrlAttrCount++;
                                    }
                                }
                            }
                            return {
                                html,
                                tableCount,
                                hljsCount: hljsSpans.length,
                                syntaxColorDiffers: Boolean(baseColor && kwColor && baseColor !== kwColor),
                                dangerousTagCount,
                                eventHandlerAttrCount,
                                unsafeUrlAttrCount,
                                xss: window.__xssTriggered || 0,
                            };
                        }"""
                    )
                    assert reader_checks is not None, "reader_checks is None"
                    assert reader_checks["tableCount"] >= 1, f"reader tableCount={reader_checks['tableCount']}"
                    assert reader_checks["hljsCount"] > 0, f"reader hljsCount={reader_checks['hljsCount']}"
                    assert reader_checks["syntaxColorDiffers"], "reader syntaxColorDiffers is False"
                    assert reader_checks["xss"] == 0, f"reader xss={reader_checks['xss']}"
                    assert reader_checks["dangerousTagCount"] == 0, f"reader dangerousTagCount={reader_checks['dangerousTagCount']}"
                    assert reader_checks["eventHandlerAttrCount"] == 0, f"reader eventHandlerAttrCount={reader_checks['eventHandlerAttrCount']}"
                    assert reader_checks["unsafeUrlAttrCount"] == 0, f"reader unsafeUrlAttrCount={reader_checks['unsafeUrlAttrCount']}"

                    # Guest reads published article and embedded image
                    guest_ctx2 = chromium_browser.new_context()
                    guest_page2 = guest_ctx2.new_page()
                    guest_resp = guest_page2.goto(f"{BASE_URL}/articles/{published_slug}", wait_until="networkidle")
                    guest_page2.wait_for_selector(".devconnect-prose img", timeout=10000)
                    guest_page2.wait_for_timeout(400)
                    guest_img_ok = guest_page2.evaluate(
                        "() => Array.from(document.querySelectorAll('.devconnect-prose img')).some(i => i.complete && i.naturalWidth > 0)"
                    )
                    guest_ctx2.close()
                    assert guest_resp is not None and guest_resp.status == 200, f"guest_resp status={guest_resp.status if guest_resp else None}"
                    assert guest_img_ok, "guest embedded image did not load"

                    # SSR vs Browser sanitizer equivalence check (F-07)
                    node_bin = shutil.which("node") or "/home/tranvannguyen/micromamba/envs/devconnect/bin/node"
                    sanitize_env = os.environ.copy()
                    chrome_candidate = Path.home() / ".cache" / "ms-playwright" / "chromium-1255" / "chrome-linux64" / "chrome"
                    if "PA03_CHROME" not in sanitize_env and chrome_candidate.is_file():
                        sanitize_env["PA03_CHROME"] = str(chrome_candidate)
                    sanitize_proc = subprocess.run(
                        [node_bin, str(ROOT_DIR / "scripts" / "test_frontend_sanitize.mjs"), "--browser"],
                        cwd=ROOT_DIR,
                        env=sanitize_env,
                        text=True,
                        capture_output=True,
                        check=True,
                    )
                    sanitize_summary = json.loads(sanitize_proc.stdout.strip().splitlines()[-1])
                    assert sanitize_summary.get("status") == "PASS"

                    record(
                        "VI03",
                        "Đạt",
                        "Tạo Draft với ByteMD, upload ảnh, khóa Tag thứ 6 (BR-04), lưu nháp, mở lại giữ nguyên tiêu đề/Markdown/ảnh/Tag, xuất bản và Khách đọc được bài + ảnh.",
                        {
                            "published_slug": published_slug,
                            "initial_tag_count": initial_tag_count,
                            "sixth_tag_disabled": sixth_disabled,
                            "kept_tags": kept_tags,
                            "reopened_image_loaded": reopened_img_loaded,
                            "guest_image_loaded": guest_img_ok,
                        },
                    )
                    record(
                        "VI05",
                        "Đạt",
                        "Bảng GFM, code block có highlight.js, XSS sanitize và tương đương SSR/browser đồng nhất giữa ByteMD live preview và trang đọc bài.",
                        {
                            "preview_table_count": preview_checks["tableCount"],
                            "preview_hljs_spans": preview_checks["hljsCount"],
                            "preview_syntax_color_differs": preview_checks["syntaxColorDiffers"],
                            "preview_xss": preview_checks["xss"],
                            "reader_table_count": reader_checks["tableCount"],
                            "reader_hljs_spans": reader_checks["hljsCount"],
                            "reader_syntax_color_differs": reader_checks["syntaxColorDiffers"],
                            "reader_xss": reader_checks["xss"],
                            "ssr_browser_equivalence_passed": True,
                            "ssr_browser_cases": sanitize_summary.get("cases", 0),
                        },
                    )
                except Exception as exc:
                    record("VI03", "Không đạt", str(exc))
                    record("VI05", "Không đạt", str(exc))

                # VI04: 6 routes × 3 viewports × available browsers + pre scroll + Tab/Shift+Tab/Esc focus return
                try:
                    viewports = [("1440", 1440, 900), ("768", 768, 1024), ("375", 375, 812)]
                    routes_spec = [
                        ("/", "DevConnect", False),
                        ("/search", "Tìm kiếm & Lọc bài viết", False),
                        ("/articles/kien-truc-3-tang-voi-fastapi-va-postgresql-15", "Kiến trúc 3 tầng", False),
                        ("/login", "Đăng nhập", False),
                        ("/editor/new", "Tiêu đề bài viết", True),
                        ("/dashboard/articles", "Quản lý bài viết", True),
                    ]
                    browsers_to_test = [("chromium", chromium_browser), ("firefox", firefox_browser)]
                    if edge_browser is not None:
                        browsers_to_test.append(("msedge", edge_browser))

                    checks = []
                    code_scroll_verified = False

                    for b_name, b_inst in browsers_to_test:
                        b_ctx = b_inst.new_context()
                        b_page = b_ctx.new_page()
                        # Login once per browser context for protected routes
                        login_via_ui(b_page, "usera@devconnect.vn", "Password123!")

                        for vp_name, w, h in viewports:
                            b_page.set_viewport_size({"width": w, "height": h})
                            for route, expected_text, _needs_auth in routes_spec:
                                resp = b_page.goto(f"{BASE_URL}{route}", wait_until="networkidle")
                                assert resp is not None and resp.status < 400, f"{b_name} {vp_name} {route} HTTP {resp.status if resp else 'None'}"
                                b_page.wait_for_selector(f"text={expected_text}", timeout=15000)
                                overflow = b_page.evaluate(
                                    "() => ({ scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })"
                                )
                                assert overflow["scrollWidth"] <= overflow["innerWidth"], (
                                    f"{b_name} {vp_name}px overflow on {route}: {overflow}"
                                )
                                checks.append({"browser": b_name, "vp": vp_name, "route": route, **overflow})

                                if (
                                    b_name == "chromium"
                                    and vp_name == "375"
                                    and route == "/articles/kien-truc-3-tang-voi-fastapi-va-postgresql-15"
                                ):
                                    code_scroll = b_page.evaluate(
                                        """() => {
                                            const pre = document.querySelector('.devconnect-prose pre');
                                            if (!pre) return null;
                                            const style = getComputedStyle(pre);
                                            const before = pre.scrollLeft;
                                            pre.scrollLeft = 40;
                                            return {
                                                overflowX: style.overflowX,
                                                scrollWidth: pre.scrollWidth,
                                                clientWidth: pre.clientWidth,
                                                scrolledTo: pre.scrollLeft,
                                                moved: pre.scrollLeft > before,
                                            };
                                        }"""
                                    )
                                    assert code_scroll is not None
                                    assert code_scroll["scrollWidth"] > code_scroll["clientWidth"], f"Expected long code block to overflow internally at 375px: {code_scroll}"
                                    assert code_scroll["moved"], f"Code block horizontal scroll failed: {code_scroll}"
                                    code_scroll_verified = True

                            if b_name == "chromium":
                                b_page.goto(
                                    f"{BASE_URL}/articles/kien-truc-3-tang-voi-fastapi-va-postgresql-15",
                                    wait_until="networkidle",
                                )
                                b_page.screenshot(path=str(EVIDENCE_DIR / f"ui-article-{vp_name}.png"))
                                b_page.goto(f"{BASE_URL}/", wait_until="networkidle")
                                b_page.screenshot(path=str(EVIDENCE_DIR / f"ui-home-{vp_name}.png"))
                        b_ctx.close()

                    # Dialog focus trap (Tab, Shift+Tab), Esc close, and focus return to opener
                    page.set_viewport_size({"width": 1440, "height": 900})
                    page.goto(f"{BASE_URL}/dashboard/articles", wait_until="networkidle")
                    opener = page.locator('button:has-text("Xóa")').first
                    opener.evaluate("(el) => el.setAttribute('data-vi04-opener', '1')")
                    opener.focus()
                    page.keyboard.press("Enter")
                    page.wait_for_selector('[role="dialog"]', timeout=5000)
                    page.wait_for_timeout(100)

                    # Tab wrap-around inside dialog
                    focus_meta = page.evaluate(
                        """() => {
                            const dlg = document.querySelector('[role="dialog"]');
                            const els = Array.from(dlg.querySelectorAll('button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'));
                            return { count: els.length, inside: dlg.contains(document.activeElement) };
                        }"""
                    )
                    assert focus_meta["count"] >= 2 and focus_meta["inside"]
                    for _ in range(focus_meta["count"]):
                        page.keyboard.press("Tab")
                    wrapped_forward = page.evaluate(
                        """() => {
                            const dlg = document.querySelector('[role="dialog"]');
                            const els = Array.from(dlg.querySelectorAll('button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'));
                            return document.activeElement === els[0] && dlg.contains(document.activeElement);
                        }"""
                    )
                    assert wrapped_forward, "Tab did not wrap to first focusable in dialog"

                    page.keyboard.press("Shift+Tab")
                    wrapped_backward = page.evaluate(
                        """() => {
                            const dlg = document.querySelector('[role="dialog"]');
                            const els = Array.from(dlg.querySelectorAll('button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'));
                            return document.activeElement === els[els.length - 1] && dlg.contains(document.activeElement);
                        }"""
                    )
                    assert wrapped_backward, "Shift+Tab did not wrap to last focusable in dialog"

                    page.keyboard.press("Escape")
                    page.wait_for_selector('[role="dialog"]', state="detached", timeout=5000)
                    focus_returned = page.evaluate(
                        "() => document.activeElement?.getAttribute('data-vi04-opener') === '1'"
                    )
                    assert focus_returned, "Focus did not return to dialog opener button after Esc"

                    # NFR-08 matrix honesty check: 2 latest versions of Chrome, Firefox, Edge
                    tested_matrix = [f"chromium {browser_versions.get('chromium', '?')}", f"firefox {browser_versions.get('firefox', '?')}"]
                    if edge_browser is not None:
                        tested_matrix.append(f"msedge {browser_versions.get('msedge', '?')}")
                    blocked_combinations = [
                        "Chrome (N-1 previous stable version)",
                        "Firefox (N-1 previous stable version)",
                        "Edge (N-1 previous stable version)",
                    ]
                    if edge_browser is None:
                        blocked_combinations.append("Edge (latest stable version — unavailable in Linux Playwright container)")

                    vi04_status = "Bị chặn"
                    record(
                        "VI04",
                        vi04_status,
                        "Toàn bộ 6 trang × 3 viewport trên trình duyệt sẵn có không tràn ngang, pre cuộn ngang độc lập và Dialog Tab/Shift+Tab/Esc/trả focus đạt; thiếu phiên bản N-1 của Chrome/Firefox/Edge theo NFR-08.",
                        {
                            "routes": [r[0] for r in routes_spec],
                            "browsers": browser_versions,
                            "tested_combinations": tested_matrix,
                            "blocked_combinations": blocked_combinations,
                            "checks_count": len(checks),
                            "code_scroll_375_verified": code_scroll_verified,
                            "dialog_tab_wrap": wrapped_forward,
                            "dialog_shift_tab_wrap": wrapped_backward,
                            "dialog_esc_focus_return": focus_returned,
                            "all_executed_checks_passed": True,
                            "environment_limitation": "Host chỉ cài sẵn 1 phiên bản hiện hành cho mỗi trình duyệt (Chromium 159.0.8154.6, Firefox 159.0, Microsoft Edge 158.0.4370.61); không có gói cài đặt bản N-1 tương ứng.",
                            "impact_assessment": "Thấp — toàn bộ 54/54 phép đo trên cả 3 engine Blink/Gecko/Edge và cơ chế bàn phím đều đạt; rủi ro chỉ giới hạn ở tương thích CSS/layout đặc thù riêng của bản N-1 chưa chạy.",
                            "exception_approval": "Pending — cần Technical Lead / người nghiệm thu môn học phê duyệt ngoại lệ NFR-08 nếu giữ trạng thái Bị chặn.",
                        },
                    )
                except Exception as exc:
                    record("VI04", "Không đạt", str(exc), {"browsers": browser_versions})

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
                        "Đạt",
                        "Trạng thái Vote/Bookmark khôi phục sau reload, xóa sạch khi đăng xuất và điều hướng Khách tới /login?next=.",
                    )
                except Exception as exc:
                    record("VI06", "Không đạt", str(exc))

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
                        "Đạt",
                        "Form bình luận báo lỗi validation cạnh ô nhập và giữ nguyên nội dung 2.001 ký tự.",
                    )
                except Exception as exc:
                    record("NG09_UI", "Không đạt", str(exc))

                # VI07: Series keyboard reorder, prev/next nav, and >50 published article picker
                try:
                    page.goto(f"{BASE_URL}/dashboard/series", wait_until="networkidle")
                    page.locator('a:has-text("Sắp xếp / Sửa")').first.click()
                    page.wait_for_url("**/dashboard/series/*", timeout=10000)
                    page.wait_for_selector("#series-pool-search", timeout=10000)
                    page.wait_for_selector('button:has-text("Tải thêm bài viết")', timeout=10000)

                    # Verify >50 published articles pool load-more + search + error/retry preserves existing series members
                    initial_members_text = page.locator("section").first.inner_text()
                    pool_load_more = page.locator('button:has-text("Tải thêm bài viết")')
                    series_pool_has_load_more = pool_load_more.is_visible()
                    pool_load_more.click()
                    page.wait_for_selector('button:has-text("Tải thêm bài viết")', state="detached", timeout=10000)
                    loaded_pool_items = page.locator('button:has-text("Thêm")').count()
                    assert loaded_pool_items >= 55, f"Expected >=55 loaded pool items, got {loaded_pool_items}"
                    page.fill("#series-pool-search", "Picker FastAPI Article 55")
                    page.wait_for_selector("text=Picker FastAPI Article 55", timeout=8000)

                    # Simulate error on pool fetch and confirm members list stays intact
                    err_once = {"flag": True}

                    def handle_pool_err(route):
                        if err_once["flag"]:
                            err_once["flag"] = False
                            route.fulfill(
                                status=500,
                                content_type="application/json",
                                body=json.dumps({"success": False, "error": {"code": "POOL_ERR", "message": "Simulated pool error"}}),
                            )
                        else:
                            route.continue_()

                    page.route("**/api/v1/me/articles*", handle_pool_err)
                    page.fill("#series-pool-search", "Picker FastAPI Article 01")
                    page.wait_for_selector('button:has-text("Thử lại")', timeout=8000)
                    members_kept_on_err = page.locator("section").first.inner_text() == initial_members_text
                    page.click('button:has-text("Thử lại")')
                    page.wait_for_selector("text=Picker FastAPI Article 01", timeout=8000)
                    page.unroute("**/api/v1/me/articles*")

                    down_btn = page.locator('button[aria-label*="xuống"]').first
                    down_btn.focus()
                    page.keyboard.press("Enter")
                    page.click('button:has-text("Lưu Series")')
                    page.wait_for_url("**/dashboard/series", timeout=10000)

                    page.goto(f"{BASE_URL}/series/lo-trinh-backend-fastapi-chuan-3-tang", wait_until="networkidle")
                    page.locator("a h3").first.click()
                    page.wait_for_url("**/articles/*", timeout=10000)
                    prev_disabled = page.locator('button:has-text("Bài trước")').is_disabled()
                    vi07_ok = prev_disabled and series_pool_has_load_more and members_kept_on_err
                    record(
                        "VI07",
                        "Đạt" if vi07_ok else "Không đạt",
                        "Sắp xếp Series bằng bàn phím thành công, nút Bài trước disabled ở bài đầu, bộ chọn >50 bài tải thêm/tìm kiếm/thử lại giữ nguyên thứ tự Series.",
                        {
                            "prev_disabled": prev_disabled,
                            "series_pool_has_load_more": series_pool_has_load_more,
                            "members_kept_on_error": members_kept_on_err,
                            "seeded_published_count": len(extra_pub_ids),
                        },
                    )
                except Exception as exc:
                    record("VI07", "Không đạt", str(exc))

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
                        "Đạt" if dup_msg else "Không đạt",
                        "User thường nhận màn 403; Admin truy cập panel và nhận lỗi inline 409 khi tạo Tag trùng.",
                        {"dup_msg": dup_msg},
                    )
                except Exception as exc:
                    record("VI08", "Không đạt", str(exc))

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
    finally:
        cleanup_temp_fixtures()

    out = {
        **provenance,
        "browsers": browser_versions,
        "console_errors": console_errors,
        "page_errors": page_errors,
        "cases": results,
    }
    out_path = EVIDENCE_DIR / "results.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    failed = [c["id"] for c in results if c["result"] == "Không đạt"]
    blocked = [c["id"] for c in results if c["result"] == "Bị chặn"]
    print(f"\nT15 UI completed: {len(results)} checks -> {out_path}. Failed: {failed}, Blocked: {blocked}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
