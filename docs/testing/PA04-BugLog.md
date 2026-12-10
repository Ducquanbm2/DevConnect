# PA04 — Nhật ký Lỗi, Điều phối Sửa lỗi & Kiểm thử lại (`T17`)

- **Người điều phối (Owner `T17`):** Trần Nhật Trường (`24120486`, GitHub `TNTruong196`)
- **Người review (Reviewer):** Nguyễn Đức Quân (`24120218`)
- **Phạm vi:** Điều phối toàn bộ lỗi phát sinh trong tích hợp & kiểm thử (`T14`–`T16`) trên nhánh `feat/pa04-implementation-and-testing` (`1269203` → `432a80c`), lưu đầy đủ chuỗi 5 thành phần: **Lần phát hiện → Kết quả thất bại → Thay đổi khắc phục (kèm Commit SHA & Owner module) → Lần retest → Regression liên quan**.
- **Lưu ý truy vết (Coordinator note):** Các lần chạy retest `t14-20261210T023709Z-2954c1`, `t15-20261210T023921Z-0d4809`, `t16-ops-20261210T023711Z-15f4b2` và `t16-perf-20261210T023920Z-f6c0b1` được ghi nhận trước khi đóng gói các commit khắc phục (`git_dirty=true`, `code_diff_sha256=c2d97a497362`). Toàn bộ fix code hiện đã có commit SHA tường minh trên `origin/feat/pa04-implementation-and-testing`, nhưng vẫn cần mở PR vào `develop` để đóng điều kiện **CI xanh trên commit sạch** (`BUG-06` / `Q08`).

---

## 1. Bảng tổng hợp điều phối lỗi (`BUG-01` → `BUG-10`)

| Mã lỗi | Mức độ | Owner module | Phân hệ / Tệp chính | Commit khắc phục (`feat/pa04`) | Ca bị ảnh hưởng | Trạng thái điều phối |
|---|---|---|---|---|---|---|
| **BUG-01** | High | Nguyễn Đức Quân *(Auth/Seed)* | `backend/app/db/seed.py` | `1269203` | `Q02`, `Q03`, `TR03–TR12`, `VI01–VI08`, `NG01–NG12` | Đã đóng & Retest Đạt |
| **BUG-02** | Low *(Runner)* | Trần Văn Nguyên *(QA)* | `scripts/run_pa04_t14_api.py` | `1269203` | `TR03`, `TR07` | Đã đóng & Retest Đạt |
| **BUG-03** | High | Trần Nhật Trường *(Upload)* | `backend/app/services/media_service.py`, `backend/tests/test_uploads.py` | `1269203` | `TR06`, `VI03` | Đã đóng & Retest Đạt |
| **BUG-04** | Medium | Trần Lê Đức Việt *(UI)* | `frontend/src/app/search/page.tsx` | `1269203` | `VI02` | Đã đóng & Retest Đạt |
| **BUG-05** | High | Nguyễn Đức Quân *(Infra/Config)* & Trần Lê Đức Việt *(Media helper)* | `.env.example`, `backend/app/core/config.py`, `docker-compose.yml`, `backend/Dockerfile`, `frontend/src/lib/media.ts`, `README.md` | `d606ae9`, `a0f1c1c`, `ac462b8`, `5a1bbec`, `299a678`, `8130690`, `e2c3788`, `11185e4` | `Q04`, `Q01–Q03`, `TR03`, `TR07`, `VI01–VI08` | Đã đóng & Retest Đạt |
| **BUG-06** | High | Nguyễn Đức Quân *(CI/Infra)* & Trần Lê Đức Việt *(Frontend)* | `.nvmrc`, `frontend/Dockerfile`, `.github/workflows/ci.yml`, `frontend/package.json`, `frontend/package-lock.json` | `49ff234`, `0b835d5`, `ddead0d`, `0a3823e`, `854ec13` | `Q08` | **Cục bộ Đạt — Còn mở cổng CI từ xa** *(chờ PR vào `develop`)* |
| **BUG-07** | Medium | Trần Lê Đức Việt *(UI Editor/Reader)* | `ByteMdEditor.tsx`, `ArticleEditorForm.tsx`, `SafeMarkdown.tsx`, `sanitize.ts`, `globals.css` | `d7a38ac`, `31d0db1`, `46b8c76`, `19184f9`, `87400a3`, `76f977d` | `VI03`, `VI04`, `VI05` | Đã đóng code & Retest Đạt *(`VI04` còn bị chặn môi trường browser `N-1`)* |
| **BUG-08** | Medium | Trần Nhật Trường *(Tags/Articles API)* & Trần Lê Đức Việt *(UI Pickers/Modal)* | `tags.py`, `articles.py`, `tag_service.py`, `article_service.py`, `search/page.tsx`, `ArticleEditorForm.tsx`, `SeriesEditorForm.tsx`, `ModalDialog.tsx` | `aac66e2`, `e97baba`, `8c90fac`, `d8d99b4`, `e38b6fd`, `9fbf28d`, `87400a3`, `b5dd613`, `4d02a06`, `997db73` | `VI02`, `VI03`, `VI07`, `TR02` | Đã đóng & Retest Đạt |
| **BUG-09** | High | Nguyễn Đức Quân *(Ops/Backup)* | `scripts/backup.sh`, `restore.sh`, `backup.ps1`, `restore.ps1`, `run_pa04_t16_ops.py` | `7164da7`, `0286bca`, `574a4c8`, `b58e4b3`, `f5690ad` | `Q06` | Đã đóng & Retest Đạt |
| **BUG-10** | Medium | Trần Văn Nguyên *(QA/Report)* | `run_pa04_t14_api.py`, `t15_ui.py`, `t16_ops.py`, `t16_perf.py`, `build_pa04.py`, `verify_pa04.py`, `submissions/PA04/*` | `888a89f`, `729cf37`, `f5690ad`, `83e9a0c`, `e255a62`, `781d45b`, `adcf06c`, `432a80c` | `TR09`, `VI02–VI05`, `Q07`, `Q08`, `T18–T20` | Đã đóng & Retest Đạt |

**Thống kê theo mức độ:** `0 Critical` · `5 High` (`4` đã đóng hoàn toàn, `1` `BUG-06` đã fix cục bộ & chờ CI từ xa) · `4 Medium` (đã đóng code; `VI04` còn chặn môi trường `N-1`) · `1 Low` (đã đóng).

---

## 2. Chuỗi minh chứng 5 thành phần chi tiết từng lỗi

### BUG-01 — Tài khoản seed `.local` bị `EmailStr` từ chối khi đăng nhập (`High` · Owner: Quân)
- **Lần phát hiện:** Đợt chạy `T14` đầu tiên trên nhánh triển khai (`1269203`, `2026-12-09`).
- **Kết quả thất bại:** `POST /api/v1/auth/login` với `usera@devconnect.local` trả `422 VALIDATION_ERROR` do `email-validator` từ chối tên miền `.local` (RFC 6762).
- **Thay đổi khắc phục (`1269203`):** Chuyển toàn bộ tài khoản seed trong `backend/app/db/seed.py` và fixtures sang `@devconnect.vn` (`admin@devconnect.vn`, `usera@devconnect.vn`, `userb@devconnect.vn`, `inactive@devconnect.vn`).
- **Lần retest:** `t14-20261210T023709Z-2954c1` (`commit 1269203`, `code_diff_sha256=c2d97a497362`): đăng nhập `200 OK` cho toàn bộ `27/27` ca `T14`.
- **Regression liên quan:** `backend/tests/test_auth.py` (`test_login_and_inactive_user_uniform_401`), `Q01`, `Q02`, `Q03`, `VI01`.

### BUG-02 — Runner `T14` nối trùng tiền tố `/api/v1` khi gọi ảnh `/api/v1/media/{uuid}` (`Low` · Owner: Nguyên)
- **Lần phát hiện:** Đợt chạy `T14` kế tiếp sau `BUG-01` (`2026-12-09`).
- **Kết quả thất bại:** `TR03` và `TR07` nhận `404` khi `httpx.Client(base_url=".../api/v1")` gọi `/api/v1/media/{uuid}` thành `/api/v1/api/v1/media/{uuid}`.
- **Thay đổi khắc phục (`1269203`):** Chuẩn hóa đường dẫn trong `scripts/run_pa04_t14_api.py` bằng `.removeprefix("/api/v1")`.
- **Lần retest:** `t14-20261210T023709Z-2954c1`: `TR03` (`owner_img=200`, `guest_img=404`, `userb_img=404`, `admin_img=404`) và `TR07` (`guest_before=404`, `guest_after=200`) đều **Đạt**.
- **Regression liên quan:** `backend/tests/test_uploads.py` (`test_upload_validation_and_controlled_media_visibility`), `TR03`, `TR07`, `Q06`.

### BUG-03 — Upload PNG hỏng CRC gây `500 Internal Server Error` (`High` · Owner: Trường)
- **Lần phát hiện:** Đợt chạy `T14` kiểm tra `TR06` (`2026-12-09`).
- **Kết quả thất bại:** Tệp PNG hỏng checksum `IDAT` khiến Pillow `Image.verify()` ném `SyntaxError` (không kế thừa `OSError`/`ValueError`), trả về HTTP `500` thay vì `422 IMAGE_INVALID`.
- **Thay đổi khắc phục (`1269203`):** Bắt thêm `SyntaxError` và `EOFError` trong `backend/app/services/media_service.py` để trả `422 IMAGE_INVALID`, bổ sung regression test PNG hỏng IDAT CRC vào `backend/tests/test_uploads.py`.
- **Lần retest:** `t14-20261210T023709Z-2954c1` (`TR06`: `mime_415=415`, `corrupt_422=422`, `oversize_413=413`, `db_delta=0`) và `pytest` (`54 passed` trên PostgreSQL 15) đều **Đạt**.
- **Regression liên quan:** `backend/tests/test_uploads.py`, `TR06`.

### BUG-04 — Race condition trên trang Tìm kiếm ghi đè từ khóa đang gõ (`Medium` · Owner: Việt)
- **Lần phát hiện:** Đợt kiểm thử giao diện `T15` cho `VI02` (`2026-12-09`).
- **Kết quả thất bại:** `useEffect` gọi `setInputQ(urlQ)` sau `await` fetch, ghi đè nội dung người dùng mới nhập khi phản hồi cũ về trễ.
- **Thay đổi khắc phục (`1269203`):** Tách `<SearchResults key={`${urlQ}|${urlTag}|${urlPage}`}>` trong `frontend/src/app/search/page.tsx`, loại bỏ đồng bộ ngược `setInputQ(urlQ)` sau `await`.
- **Lần retest:** `t15-20261210T023921Z-0d4809`: `VI02` mô phỏng trễ `/api/v1/articles` `800 ms` khi đang gõ `"BUG04_KEEP_TYPING"` — ô nhập giữ nguyên `"BUG04_KEEP_TYPING"`.
- **Regression liên quan:** `VI02` trong `scripts/run_pa04_t15_ui.py`.

### BUG-05 — Lỗi cấu hình demo `.env.example`, CORS cổng `8080` và build Docker Backend (`High` · Owner: Quân & Việt)
- **Lần phát hiện:** Đợt rà soát sau chấm PA04 (`2026-12-10`) khi kiểm tra khởi động từ `.env.example` qua Nginx `http://localhost:8080`.
- **Kết quả thất bại:**
  1. `.env.example` trỏ `NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1` còn `CORS_ORIGINS` thiếu `:8080`, gây lỗi preflight `400` khi mở demo tại `http://localhost:8080`.
  2. `backend/Dockerfile` dùng `http://deb.debian.org` bị proxy mạng cục bộ chặn khi `apt-get` (exit code `100`).
- **Thay đổi khắc phục (`d606ae9`, `a0f1c1c`, `ac462b8`, `5a1bbec`, `299a678`, `8130690`, `e2c3788`, `11185e4`):** Đưa Frontend gọi `/api/v1` cùng origin qua Nginx, bổ sung `http://localhost:8080` và `http://127.0.0.1:8080` vào `CORS_ORIGINS`, đồng bộ `ADMIN_SEED_PASSWORD`, chuyển `debian.sources` sang `https://`, thêm `frontend/src/lib/media.ts` và cập nhật `README.md`.
- **Lần retest:** `docker compose up --build -d` (từ `.env.example`) khỏe mạnh 4/4 container; `t16-ops-20261210T023711Z-15f4b2` (`Q04` Đạt gồm `503` khi dừng DB); smoke test `:8080` đạt.
- **Regression liên quan:** `backend/tests/test_config.py::test_cors_preflight_allows_nginx_demo_origin`, `Q04`, `T14`, `T15`.

### BUG-06 — Sai lệch Node/npm và lockfile `frontend/package-lock.json` (`High` · Owner: Quân & Việt)
- **Lần phát hiện:** Đợt rà soát sau chấm PA04 (`2026-12-10`): lockfile tạo bằng npm `11.21.3` gây `EUSAGE` với `npm ci --ignore-scripts` trên Node `24.12.0` + npm `11.6.2`; `.nvmrc`, `frontend/Dockerfile`, `ci.yml` chưa ghim `24.12.0`.
- **Kết quả thất bại:** Cài sạch từ lockfile lỗi trên môi trường Node `24.12.0` và phát sinh cảnh báo `ERESOLVE`.
- **Thay đổi khắc phục (`49ff234`, `0b835d5`, `ddead0d`, `0a3823e`, `854ec13`):** Ghim đồng bộ `24.12.0` + `npm 11.6.2` ở `.nvmrc`, `frontend/Dockerfile`, `.github/workflows/ci.yml`, `frontend/package.json` (kèm `highlight.js`) và tái tạo `frontend/package-lock.json`.
- **Lần retest:** `t16-ops-20261210T023711Z-15f4b2` (`Q08.details.frontend_clean_build`): trong `node:24.12.0-alpine`, `npm ci --ignore-scripts`, `lint` (`0` warnings), `typecheck` (`0` errors), `build` (`19` routes) đều `exit 0`, `tsconfig_unchanged=true`.
- **Regression liên quan & Việc còn mở:** `Q08` và `.github/workflows/ci.yml`. **Chưa đóng toàn phần:** `Q08` vẫn ở trạng thái `Bị chặn` do chưa mở PR chạy GitHub Actions từ xa trên commit sạch.

### BUG-07 — Editor tự viết thiếu ByteMD/Syntax Highlighting và xung đột cuộn `<pre><code>` (`Medium` · Owner: Việt)
- **Lần phát hiện:** Đợt rà soát sau chấm PA04 (`2026-12-10`) đối chiếu `ArticleEditorForm.tsx` với `US-06` và kiểm thử `375 px`.
- **Kết quả thất bại:** Preview tự viết không có syntax highlighting; CSS `highlight.js` đặt `overflow-x: auto` trên `code.hljs` làm `<pre>` không cuộn ngang ở `375 px`; chèn ảnh sau HTML thô thiếu dòng trống.
- **Thay đổi khắc phục (`d7a38ac`, `31d0db1`, `46b8c76`, `19184f9`, `87400a3`, `76f977d`):** Tích hợp `ByteMdEditor.tsx` (`@bytemd/react`, `gfm`, `highlight`, sanitize, hydrate ảnh Draft JWT), chuẩn hóa `SafeMarkdown.tsx` + `highlightAndSanitizeHtml`, cập nhật CSS `<pre>` cuộn ngang độc lập trong `globals.css`.
- **Lần retest:** `t15-20261210T023921Z-0d4809`: `VI03` Đạt, `VI05` Đạt (`hljs_spans=7`, `xss=0`), `VI04` xác nhận `code_scroll_375_verified=true`.
- **Regression liên quan & Việc còn mở:** `VI03`, `VI04`, `VI05`. *(Lưu ý: `VI04` vẫn đang `Bị chặn` do thiếu 3 phiên bản trình duyệt `N-1` — không phải lỗi code.)*

### BUG-08 — Bộ chọn Tag & bài viết Series chỉ lấy 50 mục trang đầu (`Medium` · Owner: Trường & Việt)
- **Lần phát hiện:** Đợt rà soát sau chấm PA04 (`2026-12-10`) trên `search/page.tsx`, `ArticleEditorForm.tsx`, `SeriesEditorForm.tsx`.
- **Kết quả thất bại:** Giao diện chỉ lấy `page=1&page_size=50`, không chọn được Tag hoặc bài viết từ trang 2+, không có tìm kiếm/tải thêm/thử lại; `ModalDialog` bị ghi đè focus khi re-render.
- **Thay đổi khắc phục (`aac66e2`, `e97baba`, `8c90fac`, `d8d99b4`, `e38b6fd`, `9fbf28d`, `87400a3`, `b5dd613`, `4d02a06`, `997db73`):** Backend (mảng Trường) bổ sung `q` (escape `%`/`_`) cho `GET /api/v1/tags`, bổ sung `q` và `exclude_hidden` cho `GET /api/v1/me/articles` (giữ `le=50`), thêm unit test `>50` mục; Frontend (mảng Việt) bổ sung tìm kiếm, `Tải thêm`, xử lý lỗi + `Thử lại` bảo toàn lựa chọn/thứ tự, sửa `ModalDialog` dùng `onCloseRef`.
- **Lần retest:** `pytest` (`54 passed`, gồm `test_public_tags_pagination_and_search_over_50` và `test_my_articles_pagination_search_and_exclude_hidden_over_50`); `t15-20261210T023921Z-0d4809`: `VI02` (56 Tag), `VI03` (56 Tag), `VI07` (58 bài) đều Đạt.
- **Regression liên quan:** `test_admin_tags.py`, `test_articles.py`, `VI02`, `VI03`, `VI04`, `VI07`.

### BUG-09 — `scripts/restore.sh` & `restore.ps1` mặc định ghi đè `/app/uploads` đang chạy (`High` · Owner: Quân)
- **Lần phát hiện:** Đợt rà soát sau chấm PA04 (`2026-12-10`) khi đối chiếu `Q06`.
- **Kết quả thất bại:** Script restore chỉ tách `target_db`, không cho chỉ định thư mục hoặc Docker volume ảnh cô lập khi thử nghiệm phục hồi.
- **Thay đổi khắc phục (`7164da7`, `0286bca`, `574a4c8`, `b58e4b3`, `f5690ad`):** Bổ sung `TARGET_UPLOADS_DIR`/`TARGET_UPLOADS_VOLUME` (`.sh` & `.ps1`), regex chống injection tên DB, `docker compose cp` binary-safe trên PowerShell, cập nhật `run_pa04_t16_ops.py` gọi trực tiếp `scripts/backup.sh` & `scripts/restore.sh`.
- **Lần retest:** `t16-ops-20261210T023711Z-15f4b2` (`Q06` Đạt): `live_uploads_untouched=true`, `pub_art=200`, `pub_sha_ok=true`, `draft_owner=200`, `draft_sha_ok=true`, `draft_guest=404`, `draft_b=404`, `draft_adm=404`.
- **Regression liên quan:** `Q06` trong `scripts/run_pa04_t16_ops.py`, `bash -n scripts/*.sh`.

### BUG-10 — Sai lệch bộ kiểm thử (`TR09`, `VI02–VI05`, `Q07`, `Q08`) và báo cáo/HTML PA04 (`Medium` · Owner: Nguyên)
- **Lần phát hiện:** Đợt rà soát sau chấm PA04 (`2026-12-10`).
- **Kết quả thất bại:** `TR09` assertion lỏng (`in (200, 404)`); `VI02–VI05` thiếu kiểm tra đầy đủ (reset trang, mở lại ảnh Draft, 6 trang `VI04`, focus trap); báo cáo ghi nhầm commit `34fad12`, lệch diễn giải `BR-05/09` và 6/7 ảnh HTML lệch SHA-256.
- **Thay đổi khắc phục (`888a89f`, `729cf37`, `f5690ad`, `83e9a0c`, `e255a62`, `781d45b`, `adcf06c`, `432a80c`):** Siết toàn bộ runner `T14/T15/T16`, lưu lịch sử `34fad12` vào `tasks/pa04-evidence/history/34fad12/`, nâng cấp `build_pa04.py` và `verify_pa04.py` (kiểm 7/7 SHA-256 ảnh & honesty gate).
- **Lần retest:** `T14` (`27/27` Đạt), `T16` (`Q04–Q07` Đạt, `Q08` Bị chặn remote CI), `T15` (`8/9` Đạt, `VI04` Bị chặn `N-1`), `scripts/verify_pa04.py` pass (`exit 0`).
- **Regression liên quan:** `scripts/verify_pa04.py`, `scripts/build_pa04.py`.

---

## 3. Hạng mục còn mở trước khi đóng hoàn toàn `T17`

1. **Mở PR tích hợp vào `develop` và chạy GitHub Actions CI xanh** để đóng hoàn toàn `BUG-06` / `Q08` (`NFR-10`).
2. **Tái xác nhận các ca retest trên clean commit (`git_dirty=false`)** để loại bỏ trạng thái `1269203-dirty` khỏi gói minh chứng nộp `T20`.
3. **Chốt quyết định `VI04` (`N-1` browsers):** hoặc chạy bổ sung 3 bản `N-1` bởi Việt, hoặc lập xác nhận *Known Limitation* do Quân phê duyệt theo quy tắc `T01`.
