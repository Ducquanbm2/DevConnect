# T10 — Bộ ca kiểm thử Auth và Vận hành (`Q01`–`Q08`)

**Phạm vi:** Tài khoản, xác thực JWT, phân quyền `USER`/`ADMIN`, `is_active`, triển khai Docker Compose + Nginx, logging/audit (`NFR-11`), sao lưu/phục hồi (`NFR-12`), hiệu năng (`NFR-01`) và bảo trì/CI (`NFR-10`).  
**Căn cứ:** SRS DevConnect, `ADR-0001` (`D01-01…D01-16`), PA03 v1.1 (30 operation, 10 bảng gồm `media_assets`), `docs/PA04-BaoCao-T01-T02.md`.  
**Ca đặc tả sâu (2 ca):** `Q03`, `Q06`.  
**Lần chạy xác nhận cuối:** Commit `1269203` (`git_dirty=true`, `code_diff_sha256=c2d97a497362`, `run_id`: `t14-20261210T023709Z-2954c1`, `t16-ops-20261210T023711Z-15f4b2`, `t16-perf-20261210T023920Z-f6c0b1`). Dữ liệu lịch sử `34fad12` được lưu tại `tasks/pa04-evidence/history/34fad12/`.

---

## 1. Danh mục 8 ca kiểm thử

| Mã | Ưu tiên | Tên ca | Yêu cầu liên quan | Kết quả |
|---|---|---|---|---|
| **Q01** | P0 | Đăng ký tài khoản thường, chuẩn hóa email và chặn nâng quyền `role` | US-11 · BR-01 · NFR-04/06 | Đạt |
| **Q02** | P0 | Bảo mật mật khẩu Argon2 (salt riêng), đăng nhập, tài khoản bị vô hiệu hóa và không lộ secret | US-11 · NFR-03/04/11 | Đạt |
| **Q03 ★** | P0 | Phân quyền theo phiên (Khách, JWT hết hạn, `is_active=false`, User, Admin) và phạm vi cập nhật hồ sơ | US-11/09 · BR-01 · NFR-04 | Đạt |
| **Q04** | P0 | Khởi động Compose + Nginx, migration/seed, health check 200/503 và độ bền volume | US-01/07 · NFR-07 | Đạt |
| **Q05** | P2 | Nhật ký truy cập (`request_id`) và log kiểm duyệt (`NFR-11`), che thông tin nhạy cảm | US-09/11 · NFR-11 | Đạt |
| **Q06 ★** | P0 | Sao lưu PostgreSQL + volume `/uploads` và phục hồi sang môi trường test riêng | US-07/09/10 · NFR-12 | Đạt |
| **Q07** | P2 | Đo hiệu năng danh sách, chi tiết, tìm kiếm với `>= 1.000` bài và `20` người dùng đồng thời | US-01/02 · NFR-01 | Đạt |
| **Q08** | P2 | Đối chiếu phân lớp kiến trúc, Alembic migration, lint, CI và độ bao phủ pytest toàn bộ 11 US | US-01…11 · NFR-10 | Bị chặn |

---

## 2. Tóm tắt các ca thường (`Q01`, `Q02`, `Q04`, `Q05`, `Q07`, `Q08`)

### Q01 — Đăng ký tài khoản thường, chuẩn hóa email và chặn nâng quyền `role`
- **Môi trường & Dữ liệu:** Build T09 qua Nginx (`/api/v1/auth/register`). Email test hợp lệ `@devconnect.vn` (do `EmailStr` từ chối `.local` theo RFC 6762 — đã ghi nhận ở `BUG-01`).
- **Các bước:**
  1. `POST /api/v1/auth/register` với email viết hoa/thường lẫn lộn `@devconnect.vn`, username hợp lệ, mật khẩu đạt chuẩn.
  2. `POST /api/v1/auth/register` với biến thể cùng email kèm khoảng trắng đầu/cuối.
  3. `POST /api/v1/auth/register` kèm `"role": "ADMIN"`.
- **Kết quả mong đợi:** Bước 1 trả `201`, email được chuẩn hóa lowercase, `role = "USER"`, không có `password_hash`. Bước 2 trả `409`. Bước 3 trả `422` (extra forbidden) và không tạo tài khoản `ADMIN`.
- **Actual Output:** (`2026-12-10T02:37:03.872312+00:00`, commit `1269203`, `run_id=t14-20261210T023709Z-2954c1`) `reg_status=201` (chuẩn hóa lowercase, `role="USER"`), `dup_status=409`, `role_status=422`. Minh chứng tại `tasks/pa04-evidence/t14/results.json`.
- **Result:** `Đạt`

### Q02 — Bảo mật mật khẩu Argon2, đăng nhập và tài khoản `is_active=false`
- **Môi trường & Dữ liệu:** Hai tài khoản seed (`usera@devconnect.vn`, `userb@devconnect.vn`) dùng chung mật khẩu thử nghiệm (`[REDACTED_TEST_PASSWORD]`) và tài khoản `inactive@devconnect.vn` (`is_active=false`).
- **Các bước:**
  1. Kiểm tra cột `password_hash` trong PostgreSQL của 2 user cùng mật khẩu.
  2. `POST /api/v1/auth/login` với mật khẩu đúng, sai mật khẩu, và tài khoản `is_active=false`.
  3. Kiểm tra response và backend log.
- **Kết quả mong đợi:** Hash sử dụng Argon2id, 2 hash khác nhau (salt riêng). Đăng nhập hợp lệ trả `200` với token; sai mật khẩu hoặc `is_active=false` trả cùng mã `401` chung (`INVALID_CREDENTIALS`), không lộ mật khẩu/hash qua API hay log.
- **Actual Output:** (`2026-12-10T02:37:04.199158+00:00`, commit `1269203`, `run_id=t14-20261210T023709Z-2954c1`) Cả 2 hash có tiền tố Argon2id (`hashes_distinct=true`), `bad_pw_status=401`, `inactive_status=401` (`INVALID_CREDENTIALS`), không lộ mật khẩu/hash trong response và log.
- **Result:** `Đạt`

### Q04 — Khởi động Compose + Nginx, health 200/503 và độ bền volume
- **Các bước:**
  1. Chạy `docker compose up -d`, chạy migration và seed.
  2. Truy cập Frontend `/api/health` và Backend `GET /api/v1/health` qua Nginx.
  3. Tạo bài viết và upload ảnh qua API, sau đó `docker compose stop db` và gọi `GET /api/v1/health`.
  4. Khởi động lại `db`, restart các container và đọc lại bài + ảnh.
- **Kết quả mong đợi:** Health trả `200` khi DB sẵn sàng, `503 SERVICE_UNAVAILABLE` khi DB dừng (không lộ connection string). Sau restart vẫn đọc được bài và ảnh trên volume bền vững.
- **Actual Output:** (`2026-12-10T02:37:26.452291+00:00`, commit `1269203`, `run_id=t16-ops-20261210T023711Z-15f4b2`) `be_health_200=200`, `fe_health_200=200`, `be_health_when_db_down=503`, `no_db_secret_leak=true`, `persisted_article_after_restart=200`, `persisted_image_sha256_match=true`. Minh chứng tại `tasks/pa04-evidence/t16/ops-results.json`.
- **Result:** `Đạt`

### Q05 — Nhật ký truy cập (`request_id`) và log kiểm duyệt (`NFR-11`)
- **Các bước:**
  1. Gửi request tới `/api/v1/health`, `/api/v1/articles/...` và `PATCH /api/v1/admin/articles/{id}/moderation`.
  2. Kiểm tra header `X-Request-ID` và đọc log container backend.
- **Kết quả mong đợi:** Log ghi đủ timestamp, `request_id`, method, path, status, duration; thao tác kiểm duyệt ghi actor, target, action, result; không chứa mật khẩu, JWT token hoặc nội dung nhạy cảm.
- **Actual Output:** (`2026-12-10T02:37:26.602513+00:00`, commit `1269203`, `run_id=t16-ops-20261210T023711Z-15f4b2`) Ghi nhận `access_log_count=5`, `moderation_audit_count=3` (`hide` và `unhide` bởi `actor_username="admin"`, `result="success"`), `sensitive_absent=true`. Minh chứng tại `tasks/pa04-evidence/t16/sample-logs.json`.
- **Result:** `Đạt`

### Q07 — Đo hiệu năng danh sách, chi tiết và tìm kiếm (`NFR-01`)
- **Các bước:**
  1. Nạp dữ liệu tải riêng `>= 1.000` bài viết `PUBLISHED`.
  2. Chạy kịch bản `20` người dùng đồng thời gọi `GET /api/v1/articles`, `GET /api/v1/articles/{slug}`, `GET /api/v1/articles?q=...&tag=...` (tổng `600` request).
- **Kết quả mong đợi:** Ghi rõ số request từng luồng, p50/p95/max và tỷ lệ request hoàn thành `<= 2,0 giây`; đạt ngưỡng `>= 95%`.
- **Actual Output:** (`2026-12-10T02:39:20.970124+00:00`, commit `1269203`, `code_diff_sha256=c2d97a497362`, `run_id=t16-perf-20261210T023920Z-f6c0b1`, máy Linux `7.0.0-44-generic` `x86_64`, Ryzen 5 5500U 12 cores, RAM 14.96 GB, Docker `29.10.1`) Tổng `public_articles_count=1004`, `concurrent_users=20`, `total_requests=600`, `total_errors=0` (`overall_error_rate_pct=0.0%`), `overall_within_2s_pct=100.0%`: luồng `list` (`200` req, `0` lỗi, p50 `163.24 ms`, p95 `230.99 ms`, max `323.24 ms`, `100.0% <= 2s`), `detail` (`200` req, `0` lỗi, p50 `179.99 ms`, p95 `261.30 ms`, max `309.01 ms`, `100.0% <= 2s`), `search` (`200` req, `0` lỗi, p50 `171.22 ms`, p95 `234.45 ms`, max `282.26 ms`, `100.0% <= 2s`). Minh chứng tại `tasks/pa04-evidence/t16/perf-results.json`.
- **Result:** `Đạt`

### Q08 — Đối chiếu kiến trúc, Alembic migration, lint, CI và pytest
- **Các bước:**
  1. Kiểm tra mã nguồn không có câu truy vấn SQL trong `backend/app/api/v1/endpoints/`.
  2. Kiểm tra `alembic current`, `ruff check .`, `pytest -q`, và frontend `lint` / `typecheck` / `build`.
- **Kết quả mong đợi:** 100% kiểm tra xanh, bao phủ đủ 11 US, 10 BR, 12 NFR và >= 30 test cases.
- **Actual Output:** (`2026-12-10T02:39:10.200610+00:00`, commit `1269203`, `code_diff_sha256=c2d97a497362`, `run_id=t16-ops-20261210T023711Z-15f4b2`)
  - Kiến trúc & Backend: `11` file router `0` vi phạm SQL (`passed=true`), `alembic_current="0001_initial_schema (head)"`, `ruff check .` (`ruff_passed=true`), `pytest -q` (`54 passed, 1 warning in 6.65s` trên PostgreSQL 15).
  - Frontend build sạch (`node:24.12.0-alpine`, `v24.12.0` / `npm 11.6.2`): `npm ci --ignore-scripts`, `npm run lint`, `npm run typecheck`, `npm run build` đều `exit 0` (`passed=true`), `tsconfig_unchanged=true`.
  - CI từ xa (`ci_for_tested_commit`): `verified=false` — thay đổi khắc phục đang ở trạng thái cục bộ (`git_dirty=true`), chưa push để GitHub Actions chạy trên đúng bản mã này.
- **Result:** `Bị chặn` *(đủ kiểm tra cục bộ backend + frontend; thiếu minh chứng CI GitHub Actions từ xa cho bản mã đang kiểm)*.

---

## 3. Đặc tả sâu (2 ca: `Q03`, `Q06`)

### Q03 ★ — Phân quyền theo phiên và phạm vi cập nhật hồ sơ

- **Context:**
  - Hệ thống chạy qua Docker Compose + Nginx trên build T09; cơ sở dữ liệu PostgreSQL đã seed User A (`usera@devconnect.vn`, `role=USER`, `is_active=true`), User bị vô hiệu hóa (`inactive@devconnect.vn`, `is_active=false`), Admin (`admin@devconnect.vn`, `role=ADMIN`, `is_active=true`), một bài `PUBLISHED` và JWT hết hạn (đã quá thời hạn `exp`).
  - Các route kiểm chứng: `GET /api/v1/users/me`, `PATCH /api/v1/users/me`, `GET /api/v1/admin/articles`, `POST /api/v1/admin/tags`.
- **Input:**
  1. Phiên Khách (không có header `Authorization`).
  2. Phiên có JWT hết hạn hoặc chữ ký sai.
  3. Phiên có JWT hợp lệ nhưng tài khoản ở DB đã chuyển `is_active=false`.
  4. Phiên User A hợp lệ: gửi `PATCH /api/v1/users/me` với `{"full_name": "Nguyen Van A", "bio": "Backend engineer"}` và thử gửi payload chứa trường cấm `{"role": "ADMIN"}` / `{"is_active": false}`.
  5. Phiên User A gọi `GET /api/v1/admin/articles` và `POST /api/v1/admin/tags`.
  6. Phiên Admin hợp lệ gọi `GET /api/v1/admin/articles`.
- **Expected Output:**
  - Khách, JWT hết hạn/sai, và tài khoản `is_active=false` đều nhận HTTP `401 UNAUTHORIZED` trên route bảo vệ (kể cả khi gửi token sai lên route `GET /api/v1/articles/{slug}`, không âm thầm hạ xuống Guest).
  - User A gọi endpoint Admin nhận `403 FORBIDDEN`; dữ liệu DB không đổi.
  - User A cập nhật `full_name`/`bio` nhận `200 OK` (header `Cache-Control: private, no-store`), thử truyền `role`/`is_active` nhận `422 VALIDATION_ERROR` và cột `role` trong PostgreSQL vẫn là `USER`.
  - Admin gọi `GET /api/v1/admin/articles` nhận `200 OK`.
- **Steps:**
  1. Gửi request tới `GET /api/v1/users/me` và `GET /api/v1/admin/articles` không kèm token.
  2. Gửi request kèm JWT hết hạn và JWT sai chữ ký tới `GET /api/v1/users/me` và `GET /api/v1/articles/{slug}`.
  3. Gửi request kèm JWT của tài khoản có `is_active=false` tới `GET /api/v1/users/me`.
  4. Dùng JWT User A gọi `PATCH /api/v1/users/me` với trường hợp lệ, rồi thử payload chứa `"role": "ADMIN"`.
  5. Dùng JWT User A gọi `GET /api/v1/admin/articles` và `POST /api/v1/admin/tags`.
  6. Dùng JWT Admin gọi `GET /api/v1/admin/articles` và đối chiếu DB bằng `psql`.
- **Actual Output:** (`2026-12-10T02:37:04.419344+00:00`, commit `1269203`, `run_id=t14-20261210T023709Z-2954c1`) `guest_me=401`, `expired_me=401`, `expired_public_route=401`, `inactive_me=401`, `user_admin_route=403`, `patch_ok=200`, `patch_role_forbidden=422`, `admin_ok=200`. Toàn bộ kiểm tra truy vấn từ `tasks/pa04-evidence/t14/results.json` khớp 100% kỳ vọng.
- **Result:** `Đạt`

### Q06 ★ — Sao lưu PostgreSQL + `/uploads` và phục hồi sang môi trường test riêng

- **Context:**
  - Hệ thống đang chạy bình thường với PostgreSQL 15 (`postgres_data`) và volume `/app/uploads` (`uploads_data`).
  - Trong DB có bài `PUBLISHED` kèm ảnh `/api/v1/media/{uuid_pub}`, một bài `DRAFT` của User A kèm ảnh `/api/v1/media/{uuid_draft}`, các Tag và Series.
- **Input:**
  - Script sao lưu (`scripts/backup.sh` / `backup.ps1`) xuất dump PostgreSQL (`pg_dump -Fc`) và nén toàn bộ thư mục `/app/uploads`.
  - Môi trường phục hồi riêng qua `scripts/restore.sh <backup_dir> devconnect_restore_test /tmp/q06_restore_uploads` (và tương đương `scripts/restore.ps1` hỗ trợ `-TargetDb`, `-TargetUploadsDir`, `-TargetUploadsVolume`): một database PostgreSQL test tách biệt (`devconnect_restore_test`) và một thư mục `/tmp/q06_restore_uploads` riêng biệt.
- **Expected Output:**
  - Tạo thành công file dump CSDL và file nén uploads trước thời điểm cập nhật/xóa thử.
  - Sau khi phục hồi sang DB test riêng và thư mục uploads riêng, nội dung bài viết, bảng `media_assets`, số lượng bản ghi khớp 100% bản gốc.
  - Đọc `GET /api/v1/articles/{slug_pub}` và `GET /api/v1/media/{uuid_pub}` trả `200` kèm đúng bytes ảnh (`sha256` khớp gốc).
  - Đọc `GET /api/v1/articles/{slug_draft}` và `GET /api/v1/media/{uuid_draft}` bằng token User A trả `200`, bằng Khách/User B/Admin trả `404` (bảo toàn quyền đọc sau restore).
- **Steps:**
  1. Ghi nhận checksum `sha256`, số lượng bài/ảnh/tag và quyền đọc hiện tại trên môi trường chính.
  2. Chạy script sao lưu tạo gói backup (PostgreSQL custom dump + archive uploads).
  3. Giả lập tạo dữ liệu thay đổi/xóa trên môi trường test rồi thực hiện phục hồi vào DB test riêng `devconnect_restore_test` và thư mục uploads riêng.
  4. Trỏ kết nối kiểm thử sang môi trường vừa phục hồi, truy vấn PostgreSQL đối chiếu bản ghi và gọi HTTP API đọc bài + ảnh công khai + ảnh Draft dưới 4 vai trò (Guest, User A, User B, Admin).
- **Actual Output:** (`2026-12-10T02:37:31.304536+00:00`, commit `1269203`, `run_id=t16-ops-20261210T023711Z-15f4b2`) Chạy trực tiếp `scripts/backup.sh` và `scripts/restore.sh` vào DB `devconnect_restore_test` và `/tmp/q06_restore_uploads` (`live_uploads_untouched=true`, `bash_syntax_ok=true`, `ps1_isolated_params_verified=true`). Gói sao lưu gồm `dump_bytes=56849`, `uploads_tar_bytes=2507`. Sau phục hồi: `pub_art=200`, `pub_sha_ok=true`, `draft_owner=200`, `draft_sha_ok=true`, `draft_guest=404`, `draft_img_guest=404`, `draft_b=404`, `draft_adm=404`, `draft_img_adm=404`. Minh chứng tại `tasks/pa04-evidence/t16/ops-results.json`.
- **Result:** `Đạt`
