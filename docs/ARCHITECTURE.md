# DevConnect – Thiết kế kiến trúc hệ thống (D03)

| Thuộc tính | Giá trị |
|---|---|
| Gói công việc | D03 – Viết thiết kế kiến trúc và cây phân rã |
| Trạng thái | Ready for peer review; chưa nghiệm thu chính thức |
| Người làm | Nguyễn Đức Quân |
| Reviewer | Trần Nhật Trường |
| Đầu vào | D01/ADR-0001, D02 mô hình quan niệm, SRS và System Design |
| Baseline đối chiếu | `develop@4a131b4` |

Tài liệu này mô tả kiến trúc mục tiêu của DevConnect trước khi triển khai đầy đủ. Các đoạn ghi **hiện trạng** chỉ dùng để phân biệt thiết kế với code scaffold; không coi thiết kế là bằng chứng chức năng đã hoàn thành. Mọi thay đổi lớn về boundary, công nghệ hoặc dữ liệu phải được cập nhật tại đây hoặc ghi thành Architecture Decision Record (ADR).

## 1. Kiến trúc tổng thể

DevConnect dùng kiến trúc 3 tầng, triển khai theo mô hình client–server:

```mermaid
flowchart TB
    B[Browser]
    N[Nginx<br/>Reverse Proxy / API Gateway]
    F[Frontend Web<br/>Next.js 16 + React + TypeScript]
    A[Backend REST API<br/>FastAPI + Python 3.11]
    S[Service Layer<br/>Business Rules + Authorization]
    M[SQLAlchemy Models / DB Session]
    P[(PostgreSQL 15)]
    U[(Uploads Volume)]

    B --> N
    N -->|/| F
    N -->|/api| A
    A --> S --> M --> P
    S --> U
```

Browser không được truy cập PostgreSQL hoặc Uploads Volume trực tiếp. Nginx là cổng vào của Demo/Release; dev local được phép gọi trực tiếp Frontend/Backend để debug theo D01.

### 1.1. Các thành phần

| Thành phần | Trách nhiệm dự kiến | Công nghệ dự kiến |
|---|---|---|
| Thành phần | Trách nhiệm | Công nghệ / nguyên tắc |
|---|---|---|
| Browser | Hiển thị UI, gửi thao tác của người dùng | Không chứa business rule tin cậy |
| Frontend Web | Route, component, form, trạng thái UI, gọi API | Next.js 16, React 19, TypeScript, TailwindCSS |
| Reverse proxy | Routing `/` và `/api`, header, giới hạn truy cập ở Demo/Release | Nginx |
| API Router | Parse HTTP, schema, dependency auth, gọi service, map status code | FastAPI; không viết SQL |
| Service | Use case, BR-01…BR-10, ownership, transaction và audit context | Python application layer |
| Model/Data access | ORM, FK, unique/check constraint, query và migration boundary | SQLAlchemy 2.0, PostgreSQL 15, Alembic |
| Upload storage | Lưu file đã kiểm tra, tách khỏi source code | Volume local ở development; object storage là hướng mở rộng |
| Delivery | Lint, test, build, review và release gate | GitHub Actions, Docker Compose |

### 1.2. Môi trường triển khai

| Môi trường | Luồng vào | Đặc điểm |
|---|---|---|
| Development | Browser → port Frontend/Backend trực tiếp | Có hot reload, seed/reset được phép, local upload volume |
| Demo/Release | Browser → Nginx → Frontend/Backend | Có healthcheck, migration, volume bền vững, không dùng secret mặc định |
| Test/CI | CI runner → Backend/Frontend commands | Database test riêng, không dùng dữ liệu production, lưu test evidence |

## 2. Cây phân rã và boundary

### Frontend

Frontend chỉ chịu trách nhiệm về presentation và trải nghiệm người dùng. Không chứa business rule hoặc truy vấn trực tiếp PostgreSQL.

Các khu vực dự kiến:

```text
frontend/
└── src/
    ├── app/             # route, layout, loading/error/not-found
    ├── components/      # UI component dùng lại, không chứa query nghiệp vụ
    ├── features/        # auth, articles, search, series, interactions, admin
    ├── lib/             # API client, auth client, sanitizer/render helper
    ├── types/           # kiểu dữ liệu và API contract phía client
    └── public/          # asset tĩnh không nhạy cảm
```

Mỗi `feature` có thể chứa view, form, query hook và mapper riêng; việc gọi API vẫn đi qua `lib/api`. Frontend chỉ quản lý trạng thái hiển thị và gửi trạng thái người dùng, không quyết định quyền truy cập.

### Backend

Backend chịu trách nhiệm về business rule, authentication/authorization, persistence và contract API.

Các khu vực dự kiến:

```text
backend/
├── app/
│   ├── api/v1/endpoints/ # HTTP router/controller và dependency
│   ├── core/             # config, security, exception, logging
│   ├── db/               # engine, session, Base và transaction primitives
│   ├── models/           # SQLAlchemy ORM và database constraints
│   ├── schemas/          # Pydantic v2 request/query/response DTO
│   ├── services/         # use case, business rule, ownership và transaction
│   └── main.py           # application entrypoint và middleware
├── migrations/           # Alembic env và versioned revisions
└── tests/                # unit, API integration và security tests
```

### 2.1. Quy tắc phụ thuộc giữa các tầng

```text
HTTP Request
    ↓
Endpoint/Router → Schema/Dependency → Service → Model/DB Session → PostgreSQL
       ↑                                  ↓
  HTTP Response ← Response Schema ← Domain result / AppError
```

- `api/v1/endpoints` chỉ xử lý HTTP, dependency và response; không gọi `db.query`, `db.execute` hoặc tự quyết định ownership.
- `schemas` validate hình dạng, kiểu, giới hạn cơ bản của input/output; không chứa truy vấn database.
- `services` là nơi thực thi BR-01…BR-10, kiểm tra quyền, lọc dữ liệu public và quản lý transaction.
- `models` khai báo ORM, FK, unique/check/index; không phụ thuộc vào FastAPI request.
- `core` cung cấp security, config, exception mapping và logging; không chứa use case của từng module.
- Luồng dependency chỉ đi xuống. Model không import service; service không import router; frontend không truy cập model/database.

## 3. Module nghiệp vụ dự kiến

| Module | Backend responsibility | Frontend area | User Story / rule chính |
|---|---|---|---|
| Auth/User | Register, login, JWT, profile, role, active state | Auth form, profile, session | US-11, BR-01, NFR-03/04 |
| Articles | Public read, search query, CRUD, Draft/Published, soft delete | Home, detail, editor, dashboard | US-01/02/06/07, BR-02/03/07 |
| Tags | Public catalog, normalize, admin CRUD | Tag filter, tag management | US-02/10, BR-04/10 |
| Series | Owner CRUD, article ordering, public navigation | Series list/detail/editor | US-08, BR-08 |
| Comments | List, create, two-level reply, logical delete | Comment thread/form | US-05, BR-06 |
| Votes | Set/cancel vote, score calculation | Upvote/downvote control | US-04, BR-05/09 |
| Bookmarks | Set/remove personal bookmark, paginated list | Save button, saved list | US-03, BR-05 |
| Uploads | Validate image, generate filename, store safely | Editor upload action | US-06, NFR-05 |
| Admin/Moderation | Hide/unhide/delete article, admin tag operations, audit context | Admin panel | US-09/10, BR-01/07 |
| Health/Operations | DB health, request ID, access log, backup/restore hooks | Health route/status | NFR-07/11/12 |

Mỗi module phải có contract tối thiểu gồm endpoint, schema, service, model/repository nếu cần và test trong `backend/tests/`. Có thể dùng model chung giữa module, nhưng ownership và business rule vẫn nằm trong service của use case tương ứng.

### 3.1. Phân rã endpoint và service

```text
api/v1/endpoints/
├── auth.py, users.py
├── articles.py, uploads.py, search.py
├── tags.py, series.py
├── comments.py, votes.py, bookmarks.py
├── admin.py
└── health.py

services/
├── auth_service.py
├── article_service.py
├── interaction_service.py
├── series_service.py
├── tag_service.py
├── admin_service.py
└── health_service.py
```

Tên file là cấu trúc mục tiêu; không coi việc tạo file là bằng chứng module đã triển khai.

## 4. Luồng dữ liệu và nguyên tắc bảo mật

### 4.1. Luồng request chuẩn

1. Browser gọi Frontend hoặc `/api/*` qua Nginx trong Demo/Release.
2. Frontend gọi REST API bằng HTTP JSON và đính access JWT khi cần.
3. FastAPI Router parse path/query/body, chạy Pydantic schema và dependency xác thực.
4. Router chuyển `db`, `current_user` và payload đã validate cho Service.
5. Service kiểm tra resource visibility, ownership, role và business rule.
6. Service mở transaction, gọi Model/SQLAlchemy, commit khi thành công hoặc rollback khi lỗi.
7. Router map domain result/error thành response contract và HTTP status.
8. Request ID, method, path, status và thời gian được ghi log; token/password/content nhạy cảm không được ghi.

### 4.2. Luồng public và protected

```text
Public article/search
  → predicate: PUBLISHED ∧ not hidden ∧ not deleted
  → query + pagination
  → public response schema

Protected mutation
  → Bearer JWT
  → active user
  → role/ownership check
  → business rule + transaction
  → response after commit
```

Không dùng việc ẩn nút ở Frontend làm cơ chế phân quyền. Backend phải kiểm tra lại mọi quyền ở endpoint/service.

### 4.3. Transaction boundary

- Auth registration: normalize email, kiểm tra trùng, hash password và insert trong transaction.
- Article create/update: article và quan hệ tag được ghi cùng transaction; lỗi một phần phải rollback toàn bộ.
- Series reorder: kiểm tra owner/article eligibility và cập nhật `position` trong transaction.
- Vote: khóa/đọc bản ghi hiện tại, set hoặc delete theo trạng thái đích, tính score rồi commit.
- Bookmark: set trạng thái theo `saved`, dựa trên unique constraint và commit idempotent.
- Comment: khóa parent khi kiểm tra cấp, ownership và `is_deleted` trước khi ghi hoặc logical delete.

Schema migration được tạo bằng Alembic, review cùng Pull Request và không sửa bảng thủ công ngoài migration.

Nguyên tắc bắt buộc:

- Không commit secret hoặc file `.env`.
- Password phải được hash; không lưu plaintext.
- JWT và permission check phải xử lý ở backend; frontend chỉ là lớp hiển thị.
- Draft chỉ trả về cho chính owner. Admin không được đọc nội dung hoặc metadata của Draft người khác; vùng kiểm duyệt chỉ gồm bài `PUBLISHED` và bài `HIDDEN`.
- Xóa bài dùng soft delete qua `deleted_at`; bản ghi đã xóa bị loại khỏi mọi truy vấn công khai và không truy cập được qua URL công khai.
- Email được chuẩn hóa `trim().lower()` tại service và được bảo vệ bằng functional unique index `LOWER(email)` trong PostgreSQL.
- Health check được tách theo tầng: Backend kiểm tra API và PostgreSQL bằng truy vấn nhẹ; Frontend có health route hoặc Docker healthcheck riêng.
- Nginx là thành phần bắt buộc trong kiến trúc tổng thể và bản Demo/Release. Môi trường dev có thể gọi trực tiếp port Frontend/Backend để debug; Nginx được tích hợp ở giai đoạn triển khai.
- Quy trình chính thức là Waterfall theo các giai đoạn của môn học; Scrum-lite với sprint một tuần chỉ dùng để quản lý công việc nội bộ.
- Các quan hệ cần uniqueness (vote, bookmark, tag normalized name) phải có database constraint, không chỉ kiểm tra ở UI.
- Upload file cần giới hạn loại file, kích thước và quyền truy cập trước khi triển khai thật.

### 4.4. Mô hình bảo mật

| Vùng | Kiểm soát bắt buộc |
|---|---|
| Identity | Password hash Argon2; JWT có `sub`, role, `iat`, `exp`; token lỗi/hết hạn trả 401 |
| Authorization | Role Admin ở backend; ownership kiểm tra tại service; Draft chỉ owner |
| Input | Pydantic type/length validation; normalize email/tag; parameterized SQLAlchemy query |
| Content | Markdown/HTML render an toàn; comment là plain text; sanitize trước khi render |
| Upload | PNG/JPEG/WebP, ≤5 MB, kiểm tra MIME + magic bytes, tên file ngẫu nhiên, volume không thực thi |
| Data | FK, unique/check/index ở PostgreSQL; transaction và rollback; soft delete đúng policy |
| Transport/config | CORS chỉ cho origin được cấu hình; secret qua environment/secret store; không log secret |
| Operations | Request ID, access log, moderation audit; health không làm lộ thông tin nhạy cảm |

### 4.5. Quy tắc hiển thị dữ liệu

- Public article/search/series/comment chỉ đọc dữ liệu thỏa BR-07.
- Owner có thể đọc Draft của chính mình qua vùng quản lý; owner khác và Admin không được đọc Draft đó.
- Admin chỉ nhận danh sách `PUBLISHED`/`HIDDEN` để moderation.
- Bookmark list chỉ trả quan hệ của `current_user`; bài không còn public chỉ được biểu diễn theo chính sách đã chốt, không làm lộ metadata.

## 5. Quyết định đã chốt và phần còn lại

Các quyết định nền tảng được ghi tại [ADR-0001](adr/0001-pa03-baseline-decisions.md), gồm:

- API contract và format lỗi thống nhất.
- Local volume cho upload ở development; object storage chỉ là hướng mở rộng production.
- Phiên bản 1.0 dùng access JWT có thời hạn; refresh token nâng cao nằm ngoài phạm vi.
- Phân trang dùng `page/page_size`, mặc định 10 và tối đa 50.
- Vote lặp lại cùng lựa chọn là idempotent; `value=0` dùng để hủy.
- Bookmark nhận `saved: boolean` như trạng thái đích.
- Admin ban đầu chỉ được cấp qua seed/khởi tạo quản trị ngoài API công khai.
- Seed/reset dữ liệu chỉ được phép trong development/test.
- Upload phải kiểm tra MIME, magic bytes, kích thước, tên file và quyền truy cập.

Các quyết định triển khai chi tiết như tên migration, công cụ seed cụ thể, cấu hình Nginx và lựa chọn object storage production sẽ được ghi trong ADR/task triển khai tương ứng, không thay đổi các nguyên tắc D01 đã chốt.

## 6. Triển khai, health và dữ liệu bền vững

### 6.1. Docker Compose development/demo

```text
docker compose
├── db        PostgreSQL 15 + postgres_data volume
├── backend   FastAPI + migrations/seed + uploads_data volume
├── frontend  Next.js 16
└── nginx     Demo/Release profile, route / và /api
```

Development có thể chạy trực tiếp ba service hiện có. Demo/Release phải bổ sung Nginx như cổng vào và cấu hình tách khỏi bind mount hot-reload. Backend không chạy `--reload` trong production.

### 6.2. Health contract

- Database health: `SELECT 1` hoặc truy vấn nhẹ, timeout ngắn.
- Backend `/api/v1/health`: trả 200 khi API và DB sẵn sàng; trả 503 khi DB lỗi.
- Frontend: health route hoặc container healthcheck riêng.
- Compose: backend phụ thuộc DB healthy; frontend/Nginx phụ thuộc backend healthy.
- Health response không chứa connection string, secret, stack trace hoặc dữ liệu người dùng.

### 6.3. Migration, backup và restore

- Mọi thay đổi model phải có Alembic revision tương ứng.
- Migration chạy trước khi traffic phục vụ phiên bản mới.
- PostgreSQL data và uploads dùng volume bền vững.
- Trước cập nhật Demo/Release phải backup PostgreSQL và uploads.
- Restore phải được thử nghiệm và xác nhận bài viết cùng ảnh còn truy cập được.

## 7. Truy vết kiến trúc với yêu cầu

| Khu vực kiến trúc | Yêu cầu được đáp ứng |
|---|---|
| Frontend/Next.js và responsive boundary | US-01…US-11, NFR-08/09 |
| Router → Schema → Service → Model | NFR-04/06/10, BR-01…BR-10 |
| PostgreSQL constraints + Alembic | NFR-06/10, BR-04/05/10 |
| JWT, role, ownership, public predicate | BR-01/02/03/07/08, NFR-03/04 |
| Sanitization và upload validation | US-05/06/07, NFR-05 |
| Pagination contract | US-01/02/03, NFR-02 |
| Nginx, health, volume, backup | NFR-07/12 |
| Request ID, access/moderation log | NFR-11 |
| Test per module và CI gate | NFR-10, Definition of Done |

## 8. Tiêu chí hoàn tất D03

- [ ] Có sơ đồ Next.js 16 → FastAPI → PostgreSQL 15 và Nginx trong Demo/Release.
- [ ] Có cây phân rã Frontend, Backend, migration, tests và các module nghiệp vụ.
- [ ] Boundary Router → Schema → Service → Model/DB được ghi rõ, cấm SQL trong Router.
- [ ] Có luồng request, transaction boundary và public/protected predicate.
- [ ] Có quyết định bảo mật cho JWT, role/ownership, password, content, upload, secret và logging.
- [ ] Có deployment/health/migration/backup và phân biệt rõ design với code hiện trạng.
- [ ] Có truy vết từ kiến trúc tới US, BR và NFR.
- [ ] Trần Nhật Trường peer-review và duyệt output; lưu link minh chứng trong workbook PA03.
