# Biên bản Code Review T03 — Auth, Alembic Migration & Seed

- **Người review:** Trần Nhật Trường (`24120486`, GitHub `TNTruong196`)
- **Ngày review:** 10/12/2026
- **Gói được review:** `T03` — *Cài đặt Auth, migration và seed theo thiết kế* (Owner theo sheet `PA04`: Nguyễn Đức Quân · `24120218`; mã nguồn hiện đang nằm trên nhánh `origin/feat/pa04-implementation-and-testing` @ `432a80c`)
- **Tệp đã rà soát trực tiếp:**
  - `backend/app/api/deps.py`
  - `backend/app/api/v1/endpoints/auth.py`, `backend/app/api/v1/endpoints/users.py`
  - `backend/app/schemas/auth.py`, `backend/app/services/auth_service.py`
  - `backend/migrations/versions/0001_initial_schema.py`
  - `backend/app/db/seed.py`
  - `backend/tests/test_auth.py`
- **Căn cứ đối chiếu:** `docs/DEVELOPMENT_PROCESS.md`, `docs/adr/0001-pa03-baseline-decisions.md` (`D01-04`, `D01-11`, `D01-12`, `D01-14`), checklist bảo mật `DEV-04`, `BR-01`, `NFR-03`, `NFR-04`, `NFR-06`, `NFR-10`.

---

## 1. Bảng kiểm tra theo Checklist Bảo mật (`DEV-04`) & Kiến trúc

| Hạng mục kiểm tra | Tệp đối chiếu | Kết quả | Bằng chứng kiểm tra trực tiếp trong code |
|---|---|---|---|
| Phân lớp 3 tầng (0 SQL trong router) | `endpoints/auth.py`, `endpoints/users.py` | Đạt | Router chỉ nhận Pydantic schema, gọi `auth_service`, trả `success_response`. |
| Chuẩn hóa email & unique không phân biệt hoa/thường (`D01-04`) | `auth_service.py`, `0001_initial_schema.py` | Đạt | `normalize_email` (`strip().lower()`), truy vấn `func.lower(User.email)`, có index `uq_users_email_lower` trong migration và bắt `IntegrityError` → `409`. |
| Chặn leo thang quyền `BR-01` | `schemas/auth.py`, `auth_service.py` | Đạt | `RegisterRequest`, `LoginRequest`, `ProfileUpdateRequest` đều khai báo `ConfigDict(extra="forbid")`; `register_user` gán cứng `role="USER"`. |
| Bảo mật mật khẩu `NFR-03` | `auth_service.py`, `core/security.py` | Đạt | Băm bằng Argon2id (`hash_password`), `UserResponse` không bao giờ trả `password_hash`. |
| Kiểm soát JWT & `is_active` (`NFR-04`) | `api/deps.py`, `auth_service.py` | Đạt | `get_optional_user` **ném `401`** nếu token hỏng/hết hạn (không hạ cấp ngầm về Guest); `get_active_user_by_id` chặn tài khoản `is_active=False`; `require_admin` trả `403` cho non-admin. |
| Thông báo lỗi đăng nhập đồng nhất | `auth_service.py` | Đạt | Sai mật khẩu, không tìm thấy user và `is_active=False` đều trả cùng `401 INVALID_CREDENTIALS`. |
| Header bảo vệ dữ liệu riêng tư | `endpoints/users.py` | Đạt | `GET/PATCH /api/v1/users/me` gắn `Cache-Control: private, no-store`. |
| Alembic Migration đầy đủ & có `downgrade()` | `0001_initial_schema.py` | Đạt | Đủ 10 bảng (9 bảng ERD + `media_assets`), có CHECK constraints (MIME, size ≤ 5 MB, pixel ≤ 25M), `uq_users_email_lower`, `ix_articles_public_feed`, `downgrade()` đầy đủ. |
| Seed an toàn & idempotent (`D01-11`, `D01-12`) | `db/seed.py` | Đạt | Chặn môi trường ngoài `{"development", "test"}`, dùng `_get_or_create_*`, tài khoản seed dùng tên miền hợp lệ `@devconnect.vn` (`admin`, `usera`, `userb`, `inactive_user`). |
| Unit tests Auth (`pytest`) | `tests/test_auth.py` | Đạt | Kiểm thử chuẩn hóa email, `409`, chặn `role="ADMIN"` (`422`), `is_active=False` (`401` đồng nhất), token hết hạn (`401`), `Cache-Control`, `X-Request-ID`. |

---

## 2. Phát hiện chi tiết (Findings)

| Mã | Mức độ | Vị trí | Phát hiện & Đề xuất | Owner |
|---|---|---|---|---|
| **T03-F01** | Minor | `backend/app/services/auth_service.py` (`authenticate_user`) | Khi `user is None`, hàm thoát sớm không chạy `verify_password`, tạo khác biệt nhỏ về thời gian phản hồi so với email tồn tại nhưng sai mật khẩu (timing side-channel). Chấp nhận cho v1.0; khuyến nghị backlog bổ sung dummy Argon2 verify khi `user is None`. | Quân |
| **T03-F02** | Minor | `backend/app/schemas/auth.py` (`RegisterRequest`, `LoginRequest`) | Nên bổ sung `@field_validator("email", mode="before")` để `strip()` khoảng trắng rõ ràng trước `EmailStr`, tránh phụ thuộc vào hành vi mặc định giữa các phiên bản `email-validator`. | Quân |
| **T03-F03** | Minor | `backend/app/db/seed.py` (dòng 104) | `settings.ADMIN_SEED_PASSWORD or "AdminPass123!"` có mật khẩu fallback cố định. Đã được bảo vệ bởi guard `ENVIRONMENT in {"development", "test"}` (đúng `D01-11` cho production), nhưng khuyến nghị bắt buộc truyền `ADMIN_SEED_PASSWORD` từ biến môi trường ngay cả ở môi trường demo. | Quân |
| **T03-F04** | **Gate Blocker** | Quy trình Git & CI | Mã nguồn `T03` hiện nằm trong nhánh chưa merge `origin/feat/pa04-implementation-and-testing` (`432a80c`), chưa có PR vào `develop` và **chưa có lần chạy GitHub Actions CI từ xa** (`ruff`, `alembic upgrade head`, `pytest -v`, `health 200/503`). *(Lưu ý: máy của người review không cài Docker/PostgreSQL local nên không tự chạy lại Compose; yêu cầu xác minh CI xanh trên GitHub Actions trước khi đóng cổng `T03`.)* | Quân / Nguyên |

---

## 3. Kết luận Review cho `T03`

- **Đánh giá mã nguồn:** **Đạt chuẩn kiến trúc & bảo mật (`Approve code with minor notes`)** — không phát hiện lỗi `Critical` hay `High` trong logic Auth, Migration và Seed.
- **Trạng thái nghiệm thu cổng `T03`:** **Chưa đóng cổng (`Pending PR + Remote CI`)** cho tới khi mã nguồn `T03` được mở PR vào `develop` và vượt qua toàn bộ job `backend-ci` trên GitHub Actions.
