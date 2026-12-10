# Biên bản Review Cổng Build T09 — Tích hợp & Duyệt Build Sẵn sàng Kiểm thử

- **Người review (Gate Approver):** Trần Nhật Trường (`24120486`, GitHub `TNTruong196`)
- **Owner `T09`:** Nguyễn Đức Quân (`24120218`)
- **Ngày review:** 10/12/2026
- **Ứng viên build được rà soát:** Nhánh `origin/feat/pa04-implementation-and-testing` (`432a80c`) và gói minh chứng `t16-ops-20261210T023711Z-15f4b2`, `t16-perf-20261210T023920Z-f6c0b1`, `t16/sample-logs.json`.
- **Giới hạn môi trường người review:** Máy của người review hiện không cài đặt `docker` / PostgreSQL local nên phần xác minh runtime Compose/DB đối chiếu trực tiếp qua cấu hình mã nguồn (`docker-compose.yml`, `nginx/nginx.conf`, `.env.example`, `scripts/*.sh`, `.github/workflows/ci.yml`) và JSON evidence thực thi; yêu cầu **GitHub Actions CI xanh từ xa** là bằng chứng độc lập bắt buộc trước khi ký đóng cổng `T09`.

---

## 1. Bảng kiểm tra tiêu chí Cổng `T09`

| Hạng mục kiểm tra (`T09` / Sheet `PA04`) | Nguồn đối chiếu | Trạng thái | Ghi chú chi tiết |
|---|---|---|---|
| Kiến trúc Compose + Nginx Reverse Proxy (`D01-10`) | `docker-compose.yml`, `nginx/nginx.conf`, `.env.example` | Đạt về cấu hình | Nginx route `/api/health` → Frontend, `/api/` → Backend (gắn `X-Request-ID`), `/` → Frontend; `.env.example` dùng `NEXT_PUBLIC_API_URL=/api/v1` cùng origin và `CORS_ORIGINS` hỗ trợ `:8080`. |
| Migration Alembic & Seed tái lập được | `0001_initial_schema.py`, `backend/app/db/seed.py` | Đạt về mã nguồn | `alembic current` ở `0001_initial_schema (head)`, seed idempotent `@devconnect.vn`, chặn môi trường ngoài `development`/`test`. |
| Health DB phản ánh thực (`200`/`503`) & độ bền volume (`NFR-07`) | `t16/ops-results.json` (`Q04`) | Đạt *(trên `1269203-dirty`)* | `be_health_200=200`, `fe_health_200=200`, `be_health_when_db_down=503`, `no_db_secret_leak=true`, `persisted_article_after_restart=200`, `persisted_image_sha256_match=true`. |
| Access log & Audit log kiểm duyệt (`NFR-11`) | `backend/app/core/logging.py`, `t16/sample-logs.json` (`Q05`) | Đạt về cấu hình & mẫu log | Structured JSON `http_access` (`request_id`, `method`, `path`, `status_code`, `duration_ms`) và `moderation_audit` (`actor_username`, `target_article_id`, `action`, `result`); `sensitive_absent=true`. |
| Công cụ Backup/Restore cô lập (`NFR-12`) | `scripts/backup.sh`, `restore.sh`, `backup.ps1`, `restore.ps1`, `Q06` | Đạt | Đã kiểm tra trực tiếp regex chống injection tên DB (`^[a-zA-Z0-9_]+$`), hỗ trợ đích cô lập `TARGET_UPLOADS_DIR`/`TARGET_UPLOADS_VOLUME`; `Q06` xác nhận `live_uploads_untouched=true` và đọc lại bài/ảnh + ACL 4 vai trò khớp SHA-256. |
| Chất lượng cục bộ Backend & Frontend | `t16/ops-results.json` (`Q08`) | Đạt cục bộ | 11 router 0 SQL, `ruff=pass`, `pytest=54 passed`, Node `v24.12.0` / npm `11.6.2` clean `npm ci --ignore-scripts` + `lint` + `typecheck` + `build` exit `0`, `tsconfig_unchanged=true`. |
| **PR về `develop` & GitHub Actions CI xanh (Backend + Frontend)** | `.github/workflows/ci.yml`, GitHub PRs/Actions, `Q08.ci_for_tested_commit` | **CHƯA ĐẠT (BLOCKER)** | **Chưa mở PR tích hợp vào `develop`**; lần chạy CI gần nhất trên GitHub Actions vẫn là `#25` của PA03 (`bf0e874`, 05/12). `Q08.ci_for_tested_commit.verified = false`. |
| **Chốt Commit sạch (`git_dirty=false`) làm build chuẩn** | `t14/t15/t16` JSON provenance | **CHƯA ĐẠT (BLOCKER)** | Toàn bộ bằng chứng chạy `T14/T15/T16` đang gắn `commit: "1269203"` với `git_dirty: true` (`code_diff_sha256: "c2d97a497362"`), chưa chốt trên commit sạch sau khi đóng gói 65 commit (`432a80c`). |

---

## 2. Kết luận Cổng `T09` & Hành động bắt buộc để mở cổng

- **Quyết định cổng `T09`:** **CHƯA DUYỆT ĐÓNG CỔNG (`REQUEST CHANGES / BLOCKED`)**.
- **2 điều kiện cụ thể để Trần Nhật Trường ký Approve ngay cho `T09`:**
  1. **Mở PR tích hợp vào `develop`** (từ nhánh PA04 đã chốt) để GitHub Actions tự động chạy và **Pass 100%** cả `backend-ci` (`ruff` + `alembic upgrade head` + `pytest -v` + `health 200/503`) và `frontend-ci` (Node `24.12.0`, `npm ci --ignore-scripts`, `lint`, `typecheck`, `build`).
  2. **Chốt một clean commit SHA (`git_dirty=false`)** làm build chuẩn bàn giao và cập nhật liên kết run GitHub Actions xanh vào `Q08` (`tasks/pa04-evidence/t16/ops-results.json`).
