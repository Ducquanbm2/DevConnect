# PA04 — Nhật ký Lỗi và Kiểm thử lại (`T17`)

Tài liệu ghi nhận đầy đủ các lỗi thực tế phát hiện trong quá trình tích hợp và kiểm thử (`T14`–`T16`) ban đầu trên `34fad12` / `1269203`, đợt khắc phục `1269203-dirty`, cũng như đợt chuẩn hóa review `PR #20` tại commit sạch **`3b119f7`** (`git_dirty=false`, `code_diff_sha256: clean`, `source_tree_sha256: fc1047b88fbcc0cc37825f6569044eeaf1d5e085a98a4f08875465cbdfdd169f`). Mỗi lỗi đều lưu đủ chuỗi 5 thành phần: **Lần phát hiện → Kết quả thất bại → Thay đổi khắc phục → Lần retest → Regression liên quan**.

---

## Bảng tổng hợp lỗi

| Mã lỗi | Mức độ | Phân hệ / Tệp | Ca bị ảnh hưởng | Trạng thái |
|---|---|---|---|---|
| **BUG-01** | High | Seed dữ liệu (`backend/app/db/seed.py`) | `Q02`, `Q03`, `TR03–TR12`, `VI01–VI08`, `NG01–NG12` | Đã đóng & Retest Đạt |
| **BUG-02** | Low *(Test Runner)* | `scripts/run_pa04_t14_api.py` | `TR03`, `TR07` | Đã đóng & Retest Đạt |
| **BUG-03** | High | `backend/app/services/media_service.py` | `TR06`, `VI03` | Đã đóng & Retest Đạt |
| **BUG-04** | Medium | `frontend/src/app/search/page.tsx` | `VI02` | Đã đóng & Retest Đạt |
| **BUG-05** | High | `.env.example`, `backend/app/core/config.py`, `docker-compose.yml`, `backend/Dockerfile`, `frontend/src/lib/media.ts` | `Q04`, `Q01–Q03`, `TR03`, `TR07`, `VI01–VI08` | Đã đóng & Retest Đạt |
| **BUG-06** | High | `.nvmrc`, `frontend/Dockerfile`, `.github/workflows/ci.yml`, `frontend/package.json`, `frontend/package-lock.json` | `Q08` | Đã đóng *(Cục bộ Đạt; CI từ xa chờ push)* |
| **BUG-07** | Medium | `frontend/src/features/articles/ByteMdEditor.tsx`, `ArticleEditorForm.tsx`, `SafeMarkdown.tsx`, `frontend/src/lib/sanitize.ts`, `frontend/src/app/globals.css` | `VI03`, `VI04`, `VI05` | Đã đóng & Retest Đạt *(VI04 còn chặn N-1 browser)* |
| **BUG-08** | Medium | `backend/app/api/v1/endpoints/tags.py`, `articles.py`, `services/tag_service.py`, `article_service.py`, `search/page.tsx`, `ArticleEditorForm.tsx`, `SeriesEditorForm.tsx` | `VI02`, `VI03`, `VI07`, `TR02` | Đã đóng & Retest Đạt |
| **BUG-09** | High | `scripts/backup.sh`, `scripts/restore.sh`, `scripts/backup.ps1`, `scripts/restore.ps1`, `scripts/run_pa04_t16_ops.py` | `Q06` | Đã đóng & Retest Đạt |
| **BUG-10** | Medium | `scripts/run_pa04_t14_api.py`, `run_pa04_t15_ui.py`, `run_pa04_t16_ops.py`, `run_pa04_t16_perf.py`, `build_pa04.py`, `verify_pa04.py`, `submissions/PA04/*` | `TR09`, `VI02`, `VI03`, `VI04`, `VI05`, `Q07`, `Q08`, `T18–T20` | Đã đóng & Retest Đạt |
| **BUG-11** | High *(CI Blocker, F-01)* | `scripts/pa03_schema.py`, `backend/tests/test_pa03_schema.py`, `docker-compose.yml`, `submissions/PA03/*` | `Q08` (`pa03-artifacts` CI) | Đã đóng *(Cục bộ Đạt; chờ CI push)* |
| **BUG-12** | Medium *(Hardening, F-06/F-07)* | `backend/app/core/{rate_limit.py,config.py,exceptions.py}`, `auth.py`, `main.py`, `docker-compose.yml`, `frontend/src/lib/sanitize.ts`, `scripts/test_frontend_sanitize.mjs`, `.github/workflows/ci.yml` | `Q01–Q03`, `Q08`, `VI05` | Đã đóng & Retest Đạt |

---

## Chuỗi minh chứng chi tiết từng lỗi

### BUG-01 — Tài khoản seed `.local` bị `EmailStr` từ chối khi đăng nhập (`High`)
- **Lần phát hiện:** Đợt chạy `T14` đầu tiên trên nhánh triển khai (`1269203`, `2026-12-09`).
- **Kết quả thất bại:** `POST /api/v1/auth/login` với `usera@devconnect.local` trả `422 VALIDATION_ERROR` do `email-validator` từ chối tên miền `.local` (RFC 6762).
- **Thay đổi khắc phục:** Chuyển toàn bộ tài khoản seed trong `backend/app/db/seed.py` và fixtures kiểm thử sang `@devconnect.vn` (`admin@devconnect.vn`, `usera@devconnect.vn`, `userb@devconnect.vn`, `inactive@devconnect.vn`).
- **Lần retest:** `t14-20261210T023709Z-2954c1` (`commit 1269203`, `code_diff_sha256: c2d97a497362`): đăng nhập `200 OK` cho toàn bộ `27/27` ca `T14`.
- **Regression liên quan:** `backend/tests/test_auth.py` (`test_login_and_inactive_user_uniform_401`), `Q01`, `Q02`, `Q03`, `VI01`.

### BUG-02 — Runner `T14` nối trùng tiền tố `/api/v1` khi gọi ảnh `/api/v1/media/{uuid}` (`Low`, Test Runner)
- **Lần phát hiện:** Đợt chạy `T14` kế tiếp sau `BUG-01` (`2026-12-09`).
- **Kết quả thất bại:** `TR03` và `TR07` nhận `404` khi `httpx.Client(base_url=".../api/v1")` gọi trực tiếp `/api/v1/media/{uuid}` thành `/api/v1/api/v1/media/{uuid}`.
- **Thay đổi khắc phục:** Chuẩn hóa đường dẫn trong `scripts/run_pa04_t14_api.py` bằng `.removeprefix("/api/v1")`.
- **Lần retest:** `t14-20261210T023709Z-2954c1`: `TR03` (`owner_img=200`, `guest_img=404`, `userb_img=404`, `admin_img=404`) và `TR07` (`guest_before=404`, `guest_after=200`) đều **Đạt**.
- **Regression liên quan:** `backend/tests/test_uploads.py` (`test_upload_validation_and_controlled_media_visibility`), `TR03`, `TR07`, `Q06`.

### BUG-03 — Upload PNG hỏng CRC gây `500 Internal Server Error` (`High`)
- **Lần phát hiện:** Đợt chạy `T14` kiểm tra `TR06` (`2026-12-09`).
- **Kết quả thất bại:** Tệp PNG bị hỏng checksum `IDAT` khiến Pillow `Image.verify()` ném `SyntaxError` (không kế thừa `OSError`/`ValueError`), trả về HTTP `500` thay vì `422 IMAGE_INVALID`.
- **Thay đổi khắc phục:** Bắt thêm `SyntaxError` và `EOFError` trong `backend/app/services/media_service.py` để trả `422 IMAGE_INVALID`, đồng thời thêm regression test vào `backend/tests/test_uploads.py`.
- **Lần retest:** `t14-20261210T023709Z-2954c1` (`TR06`: `mime_415=415`, `corrupt_422=422`, `oversize_413=413`, `db_delta=0`) và `pytest` (`54 passed` trên PostgreSQL 15) đều **Đạt**.
- **Regression liên quan:** `backend/tests/test_uploads.py` (test PNG hỏng IDAT CRC), `TR06`.

### BUG-04 — Race condition trên trang Tìm kiếm ghi đè từ khóa đang gõ (`Medium`)
- **Lần phát hiện:** Đợt kiểm thử giao diện `T15` cho `VI02` (`2026-12-09`).
- **Kết quả thất bại:** `useEffect` gọi `setInputQ(urlQ)` sau khi `await` fetch xong, ghi đè nội dung người dùng mới nhập khi phản hồi cũ về trễ.
- **Thay đổi khắc phục:** Tách `<SearchResults key={`${urlQ}|${urlTag}|${urlPage}`}>` trong `frontend/src/app/search/page.tsx`, loại bỏ đồng bộ ngược `setInputQ(urlQ)` sau `await`.
- **Lần retest:** `t15-20261210T023921Z-0d4809` (`commit 1269203`, `code_diff_sha256: c2d97a497362`): `VI02` mô phỏng trễ phản hồi `/api/v1/articles` bằng `page.route` (800 ms) khi đang nhập `"BUG04_KEEP_TYPING"` — giá trị ô nhập giữ nguyên `"BUG04_KEEP_TYPING"`.
- **Regression liên quan:** `VI02` trong `scripts/run_pa04_t15_ui.py` (regression trễ phản hồi tự động).

### BUG-05 — Lỗi cấu hình demo `.env.example`, CORS cổng `8080` và build Docker Backend (`High`)
- **Lần phát hiện:** Đợt rà soát sau chấm PA04 (`2026-12-10`) khi kiểm tra khởi động từ `.env.example` qua Nginx `http://localhost:8080`.
- **Kết quả thất bại:**
  1. `.env.example` đặt `NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1` còn `CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000` (và giữ biến cũ `INITIAL_ADMIN_EMAIL=admin@devconnect.local`), khiến trình duyệt mở demo ở `http://localhost:8080` gửi preflight cross-origin tới `:8000` và nhận `400`.
  2. `backend/Dockerfile` dùng nguồn `http://deb.debian.org`, bị proxy mạng cục bộ (`10.232.0.1:8000`) chuyển hướng sang HTML khi `apt-get` khiến `docker compose up --build` thất bại (exit code `100`).
- **Thay đổi khắc phục:**
  - Cập nhật `.env.example`, `backend/app/core/config.py`, `docker-compose.yml` để Frontend gọi `/api/v1` cùng origin qua Nginx, mở rộng `CORS_ORIGINS` gồm `http://localhost:8080` và `http://127.0.0.1:8080`, đồng bộ `ADMIN_SEED_PASSWORD=AdminPass123!`, thêm `NGINX_PORT=8080` và `frontend/src/lib/media.ts`.
  - Cập nhật `backend/Dockerfile` chuyển `debian.sources` sang `https://`.
  - Cập nhật `README.md` với URL demo `http://localhost:8080`, endpoint health (`/api/health`, `/api/v1/health`), migration và seed.
- **Lần retest:** `docker compose up --build -d` (khởi động từ `.env.example`) khỏe mạnh 4/4 container; smoke test từ `http://localhost:8080`: health `200`, CORS `OPTIONS` `200` (`access-control-allow-origin: http://localhost:8080`), login `200`, upload `201`, Draft image ACL `200/404`; `t16-ops-20261210T023711Z-15f4b2` (`Q04` Đạt, gồm `503` khi dừng DB).
- **Regression liên quan:** `backend/tests/test_config.py::test_cors_preflight_allows_nginx_demo_origin`, `Q04`, `T14`, `T15`.

### BUG-06 — Sai lệch Node/npm và lockfile `frontend/package-lock.json` (`High`)
- **Lần phát hiện:** Đợt rà soát sau chấm PA04 (`2026-12-10`): lockfile cũ tạo bằng npm `11.21.3` gây `EUSAGE` với `npm ci --ignore-scripts` trên Node `24.12.0` + npm `11.6.2` trong môi trường kiểm tra trước đó, đồng thời xuất hiện 3 cảnh báo `ERESOLVE` với `eslint@10.16.0`.
- **Kết quả thất bại:** Phiên bản Node trong `.nvmrc` (`24`), `frontend/Dockerfile` (`node:24-alpine`), `.github/workflows/ci.yml` (`node-version: '24'`) chưa ghim về `24.12.0`; `highlight.js` chưa khai báo trực tiếp trong `frontend/package.json`.
- **Thay đổi khắc phục:** Ghim `24.12.0` (kèm npm `11.6.2`) đồng nhất tại `.nvmrc`, `frontend/Dockerfile` (`node:24.12.0-alpine`), `.github/workflows/ci.yml` (`node-version: '24.12.0'`), `README.md`; bổ sung `engines` (`node >=24.12.0 <25`, `npm >=11.6.2 <12`) và `highlight.js` vào `frontend/package.json`; tái tạo `frontend/package-lock.json` bằng `node:24.12.0-alpine` (npm `11.6.2`).
- **Lần retest:** Xác minh từ bản sạch không có `node_modules`/`.next` trong `node:24.12.0-alpine` (`t16-ops-20261210T023711Z-15f4b2`, `Q08.details.frontend_clean_build`): `npm ci --ignore-scripts`, `npm run lint` (0 warnings), `npm run typecheck` (0 lỗi), `npm run build` (19 routes) đều pass (`exit 0`), `frontend/tsconfig.json` không bị thay đổi.
- **Regression liên quan:** `Q08` (`frontend_clean_build`), `.github/workflows/ci.yml`. *(Lưu ý: `Q08` ở trạng thái `Bị chặn` cho điều kiện CI từ xa do thay đổi cục bộ chưa push lên GitHub Actions).*

### BUG-07 — Editor tự viết thiếu ByteMD/Syntax Highlighting và xung đột cuộn `<pre><code>` (`Medium`)
- **Lần phát hiện:** Đợt rà soát sau chấm PA04 (`2026-12-10`) đối chiếu `ArticleEditorForm.tsx`, `sanitize.ts` với baseline `US-06`, và kiểm thử `375 px` trên `<pre><code>` sau khi nạp `highlight.js/styles/github-dark.css`.
- **Kết quả thất bại:**
  1. `ArticleEditorForm.tsx` và `sanitize.ts` dùng hàm `renderMarkdownPreview` tự viết không tô màu cú pháp.
  2. CSS mặc định của `highlight.js/styles/github-dark.css` đặt `overflow-x: auto` trên `code.hljs`, làm thẻ `<pre>` cha giữ `scrollWidth=343 == clientWidth=343` thay vì tự cuộn ngang ở `375 px`.
  3. Khi upload ảnh ngay sau dòng HTML thô không có dòng trống, CommonMark gộp dòng ảnh vào khối HTML.
- **Thay đổi khắc phục:**
  - Tích hợp ByteMD (`ByteMdEditor.tsx` dùng `@bytemd/react`, `@bytemd/plugin-gfm`, `@bytemd/plugin-highlight`, `sanitizeByteMdSchema`, tự động `split`/`tab` theo viewport và hydrate ảnh Draft có JWT qua `MutationObserver`) vào `ArticleEditorForm.tsx`.
  - Bỏ `renderMarkdownPreview` tự viết trong `sanitize.ts`, bổ sung `highlightAndSanitizeHtml` dùng `highlight.js` + `sanitizeHtml` 2 vòng cho `SafeMarkdown.tsx`, hỗ trợ `cover_image_url` trong `articles/[slug]/page.tsx`.
  - Cập nhật `globals.css` để `<pre>` là vùng cuộn ngang độc lập (`pre code.hljs { width: max-content; min-width: 100%; overflow-x: visible; }`) và thêm dòng trống `\n\n` khi chèn ảnh sau upload.
- **Lần retest:** `t15-20261210T023921Z-0d4809`: `VI03` Đạt (`reopened_image_loaded=true`, `guest_image_loaded=true`), `VI05` Đạt (`preview_table_count=1`, `preview_hljs_spans=7`, `preview_syntax_color_differs=true`, `preview_xss=0`, `reader_table_count=1`, `reader_hljs_spans=7`, `reader_syntax_color_differs=true`, `reader_xss=0`), `VI04` kiểm tra `code_scroll_375_verified=true`.
- **Regression liên quan:** `VI03`, `VI04`, `VI05`, `Q08` (`next build`).

### BUG-08 — Bộ chọn Tag & bài viết Series chỉ lấy 50 mục trang đầu (`Medium`)
- **Lần phát hiện:** Đợt rà soát sau chấm PA04 (`2026-12-10`) trên `search/page.tsx`, `ArticleEditorForm.tsx` và `SeriesEditorForm.tsx`.
- **Kết quả thất bại:** Giao diện chỉ gọi `page=1&page_size=50`, không thể chọn Tag hoặc bài xuất bản ở trang 2+, không có tìm kiếm/tải thêm hay xử lý lỗi thử lại.
- **Thay đổi khắc phục:**
  - Backend: thêm tham số `q` (escape `%`/`_`) cho `GET /api/v1/tags`, thêm `q` và `exclude_hidden` cho `GET /api/v1/me/articles` (vẫn giữ `le=50` theo `NFR-02`).
  - Frontend: bổ sung tìm kiếm, nút `Tải thêm Tag` / `Tải thêm bài viết`, trạng thái đang tải, lỗi và `Thử lại` tại `search/page.tsx`, `ArticleEditorForm.tsx`, `SeriesEditorForm.tsx`, bảo toàn Tag đã chọn và thứ tự Series khi tải thêm hoặc lỗi.
  - Sửa `ModalDialog.tsx` dùng `onCloseRef` để không ghi đè focus ban đầu khi parent re-render, đảm bảo trả focus về nút mở khi đóng bằng `Esc`.
- **Lần retest:** `pytest` thêm `test_public_tags_pagination_and_search_over_50` và `test_my_articles_pagination_search_and_exclude_hidden_over_50` (54/54 pass); `t15-20261210T023921Z-0d4809`: `VI02` (56 Tag), `VI03` (56 Tag), `VI07` (58 bài xuất bản gồm 55 bài seed thêm) đều kiểm tra tải thêm, tìm kiếm, mô phỏng lỗi `500` + `Thử lại` và bảo toàn lựa chọn/thứ tự thành công.
- **Regression liên quan:** `backend/tests/test_admin_tags.py`, `backend/tests/test_articles.py`, `VI02`, `VI03`, `VI04`, `VI07`.

### BUG-09 — `scripts/restore.sh` & `restore.ps1` mặc định ghi đè `/app/uploads` đang chạy (`High`)
- **Lần phát hiện:** Đợt rà soát sau chấm PA04 (`2026-12-10`) khi đối chiếu `Q06` với `scripts/restore.sh` và `scripts/restore.ps1`.
- **Kết quả thất bại:** Script bàn giao chỉ nhận `target_db`, không cho chỉ định thư mục hoặc Docker volume ảnh đích khi phục hồi thử nghiệm, trong khi `Q06` trước đó tự chạy lệnh thủ công vào `/tmp/q06_restore`.
- **Thay đổi khắc phục:** Đồng bộ `scripts/backup.sh`, `scripts/restore.sh`, `scripts/backup.ps1`, `scripts/restore.ps1` hỗ trợ chỉ định cả DB đích và thư mục hoặc Docker volume ảnh đích (`TARGET_UPLOADS_DIR`, `TARGET_UPLOADS_VOLUME` / `-TargetUploadsDir`, `-TargetUploadsVolume`), kiểm tra regex tên DB chống injection, và dùng `docker compose cp` trên PowerShell để tránh hỏng byte nhị phân. Cập nhật `run_pa04_t16_ops.py` gọi trực tiếp `scripts/backup.sh` và `scripts/restore.sh`.
- **Lần retest:** `t16-ops-20261210T023711Z-15f4b2` (`Q06` Đạt): chạy trực tiếp `scripts/backup.sh` và `scripts/restore.sh` vào `devconnect_restore_test` + `/tmp/q06_restore_uploads`, xác nhận `live_uploads_untouched=true`, `pub_art=200`, `pub_sha_ok=true`, `draft_owner=200`, `draft_sha_ok=true`, `draft_guest=404`, `draft_img_guest=404`, `draft_b=404`, `draft_adm=404`, `draft_img_adm=404`.
- **Regression liên quan:** `Q06` trong `scripts/run_pa04_t16_ops.py`, `bash -n scripts/*.sh`.

### BUG-10 — Sai lệch bộ kiểm thử (`TR09`, `VI02–VI05`, `Q07`, `Q08`) và báo cáo/HTML PA04 (`Medium`)
- **Lần phát hiện:** Đợt rà soát sau chấm PA04 (`2026-12-10`).
- **Kết quả thất bại:**
  1. `TR09` trong `run_pa04_t14_api.py` chấp nhận `in (200, 404)` và ghép sai slug bài thành phần.
  2. `VI02` chưa kiểm lọc Tag, phân trang, reset `page=1` và regression `BUG-04`; `VI03` chưa kiểm mở lại giữ nguyên Markdown/ảnh/Tag và Khách đọc ảnh; `VI05` chưa kiểm DOM `<table>` và màu `hljs`; `VI04` chỉ đo 4 trang (thiếu `/editor/new`, `/dashboard/articles`), thiếu kiểm tra `Tab`/`Shift+Tab`/trả focus và chưa phân biệt tổ hợp N-1 bị chặn.
  3. Báo cáo PA04 ghi commit kế hoạch `34fad12` thay vì commit triển khai, lệch số liệu `VI02`/`VI03` với JSON, diễn giải chưa chuẩn `BR-05`/`BR-09`, và 6/7 ảnh nhúng trong HTML lệch hash SHA-256 so với file PNG trên đĩa.
- **Thay đổi khắc phục:** Khắc phục toàn bộ runner `T14`/`T15`/`T16`, chuẩn hóa diễn giải `BR-05`/`BR-09`, bảo tồn lịch sử `34fad12` tại `tasks/pa04-evidence/history/34fad12/`, đồng bộ 100% số liệu & nguồn gốc từ JSON mới, nâng cấp `build_pa04.py` (thêm badge `Bị chặn`) và `verify_pa04.py` (kiểm tra SHA-256 7/7 ảnh HTML vs PNG đĩa, đối chiếu JSON/commit/kết quả và chặn kết luận `40/40 Đạt` khi còn ca `Bị chặn`).
- **Lần retest:** Toàn bộ `T14` (`t14-20261211T150058Z-bcc093`, `27/27` Đạt), `T16` (`t16-ops-20261211T150100Z-6b7bf9` & `t16-perf-20261211T150310Z-0f17af`, `Q04–Q07` Đạt, `Q08` Bị chặn ở CI từ xa), `T15` (`t15-20261211T150450Z-e48cc9`, `8/9` Đạt, `VI04` Bị chặn N-1), chạy trên commit sạch `3b119f7` (`git_dirty=false`, `code_diff_sha256: clean`).
- **Regression liên quan:** `scripts/verify_pa04.py`, `scripts/build_pa04.py`, `scripts/pa04_provenance.py`.

### BUG-11 — `scripts/pa03_schema.py` lỗi `ast.literal_eval` với `default=uuid.uuid4` làm fail job `pa03-artifacts` (`High`, `F-01`)
- **Lần phát hiện:** Review PR `#20` và GitHub Actions run `#48490553928` (`2026-12-11`).
- **Kết quả thất bại:** Job `PA03 Diagrams, Artifact Verification & Negative Tests` thất bại ở bước `Verify committed submission and source provenance` vì `scripts/pa03_schema.py` gọi `ast.literal_eval(v)` trên `<ast.Attribute>` của `MediaAsset.id` (`default=uuid.uuid4`).
- **Thay đổi khắc phục:** Thay thế bằng `literal_const()` và `format_default()` phân biệt literal, lời gọi (`func.now()`), thuộc tính callable (`uuid.uuid4`) và từ chối biểu thức không an toàn; trích xuất đầy đủ bảng `media_assets` trong `supplementary_tables`; bổ sung unit test `backend/tests/test_pa03_schema.py` (gắn mount `/repo/scripts/pa03_schema.py` read-only trong `docker-compose.yml`); tái tạo và xác minh `submissions/PA03/*` qua `build_pa03.mjs`, `verify_pa03.mjs`, `test_pa03_verifier.mjs`.
- **Lần retest:** Trên `3b119f7` (`t16-ops-20261211T150100Z-6b7bf9`): `Q08.details.pa03_ci_verification` pass 100% (`schema_ok=true`, `verify_ok=true`, `negative_tests_ok=true` — chặn đủ 6 đột biến), `pytest` đạt `67 passed` gồm 3 test mới ở `test_pa03_schema.py`.
- **Regression liên quan:** `backend/tests/test_pa03_schema.py`, `scripts/verify_pa03.mjs`, `scripts/test_pa03_verifier.mjs`.

### BUG-12 — Thiếu rate limit cho Auth, guard biến seed ở non-dev và nhánh SSR fallback của `sanitize.ts` yếu (`Medium`, `F-06`, `F-07`)
- **Lần phát hiện:** Báo cáo review tĩnh PR `#20` (`nhanxet.md`, mục `F-06` và `F-07`, `2026-12-11`).
- **Kết quả thất bại:**
  1. `/api/v1/auth/register` và `/api/v1/auth/login` chưa có rate limit; `docker-compose.yml` có fallback `ADMIN_SEED_PASSWORD` và `Settings` chưa chặn đủ chuỗi secret mẫu hay biến `ADMIN_SEED_PASSWORD` ở `production`/`staging`/`demo`.
  2. `sanitize.ts` nhánh SSR (khi thiếu `DOMParser`) chỉ lọc `<script>` đơn giản, không kiểm allowlist thẻ/thuộc tính/URL như nhánh browser.
- **Thay đổi khắc phục:**
  - Backend: thêm `RateLimitError` (`429`, header `Retry-After`) trong `exceptions.py`/`main.py`, `SlidingWindowRateLimiter` (`backend/app/core/rate_limit.py`) gắn vào `auth.py`, siết `UNSAFE_JWT_SECRETS` + cấm `ADMIN_SEED_PASSWORD` ngoài `development`/`test` trong `config.py`, bỏ fallback `ADMIN_SEED_PASSWORD` trong `docker-compose.yml` kèm ghi chú hardening tại `.env.example`/`README.md`.
  - Frontend: bổ sung `sanitizeHtmlServerFallback` theo đúng allowlist thẻ/thuộc tính, decode HTML entity + chặn ký tự điều khiển trong `isSafeUrl`, đồng bộ `DROP_CONTAINER_TAGS` ở cả SSR và `DOMParser`; thêm script `scripts/test_frontend_sanitize.mjs` chạy trong `.github/workflows/ci.yml` và `T15`/`T16`.
- **Lần retest:** Trên `3b119f7`: `pytest` đạt `67 passed` (gồm `test_auth_endpoints_enforce_rate_limit` và kiểm tra config production); `t15-20261211T150450Z-e48cc9` (`VI05`) xác nhận `ssr_browser_equivalence_passed=true` (`16/16` ca SSR ≡ Browser) và `t16-ops-20261211T150100Z-6b7bf9` (`Q08`) chạy sạch `sanitizer_ssr_regression_included=true`.
- **Regression liên quan:** `backend/tests/test_auth.py`, `backend/tests/test_config.py`, `scripts/test_frontend_sanitize.mjs`.
