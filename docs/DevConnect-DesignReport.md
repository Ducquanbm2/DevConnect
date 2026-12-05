# DevConnect · Báo cáo thiết kế phần mềm (PA03)

> **Bản nộp PA03 hoàn thiện ngày 05/12/2026:** [Markdown](../submissions/PA03/24120218_24120486_24120245_24120205.md) · [HTML offline](../submissions/PA03/24120218_24120486_24120245_24120205.html). Phần tổng hợp bên dưới được giữ làm nguồn lịch sử; các quyết định ảnh, phạm vi UI và API ở bản nộp thay cho những câu hỏi/nhãn chờ bàn giao cũ.

**Môn học** Nhập môn Công nghệ Phần mềm · **Người tổng hợp** Trần Văn Nguyên, 24120205

**Bản làm việc ngày 03/12/2026** · Đối chiếu mã nguồn tại `develop@4a131b4`.

DevConnect cho phép tác giả xuất bản bài viết kỹ thuật bằng Markdown và tổ chức chúng thành chuỗi học tập. Độc giả có thể tìm bài công khai theo tiêu đề hoặc nhãn. Thành viên có thể lưu, đánh giá và thảo luận ngay trên bài đọc. Báo cáo trình bày mô hình nghiệp vụ của toàn hệ thống, cấu trúc lưu trữ và hợp đồng giữa giao diện và API cho ba loại tương tác này.

| Nội dung | Đầu vào và tình trạng bàn giao |
|---|---|
| D01 · Baseline và quyết định | [ADR-0001](adr/0001-pa03-baseline-decisions.md) đã chốt các quy tắc Draft, ownership, soft delete, comment, vote, bookmark, seed, upload, health và API. Trường phụ trách peer-review; chưa nghiệm thu chính thức. |
| D02 · Mô hình quan niệm | Mục 2. Đã hoàn thiện thực thể, quan hệ, cardinality, ràng buộc nghiệp vụ và phân biệt với ERD vật lý. Quân phụ trách review; chưa nghiệm thu chính thức. |
| D03 · Kiến trúc và cây phân rã | Mục 3. Đã bổ sung kiến trúc 3 tầng, Nginx Demo/Release, cây module, boundary Router/Schema/Service/Model, luồng request, transaction, bảo mật, triển khai và truy vết US/BR/NFR. Trường phụ trách review; chưa nghiệm thu chính thức. |
| D06 · Dữ liệu tương tác | Mục 4.2. Đã đối chiếu ba model, lớp timestamp dùng chung và gắn mã BR-05/06/09. Trường phụ trách duyệt, đối chiếu lại khi bàn giao ERD D04. |
| D09 · API và tuần tự tương tác | Mục 6. Đã bổ sung sơ đồ tuần tự xóa bình luận, mã lỗi chuẩn và ví dụ phân trang. Quân phụ trách duyệt sau khi có D03 và D06. |
| D12 · Tổng hợp báo cáo | Các mục kiến trúc, ERD, dữ liệu còn lại và UI hiện giữ khung tổng hợp tạm từ tài liệu có sẵn, chờ ghép bản bàn giao D03–D05, D07, D08, D10 và xác nhận % đóng góp thực tế của nhóm trước khi chốt và chuyển sang định dạng nộp độc lập. |

## Mục lục

1. [Bảng đánh giá thành viên](#1-bảng-đánh-giá-thành-viên)
2. [Mô hình quan niệm](#2-mô-hình-quan-niệm)
3. [Thiết kế kiến trúc](#3-thiết-kế-kiến-trúc)
4. [Thiết kế dữ liệu](#4-thiết-kế-dữ-liệu)
   - [4.1. Sơ đồ dữ liệu](#41-sơ-đồ-dữ-liệu)
   - [4.2. Đặc tả dữ liệu tương tác](#42-đặc-tả-dữ-liệu-tương-tác)
   - [4.3. Đặc tả các bảng còn lại](#43-đặc-tả-các-bảng-còn-lại)
5. [Thiết kế giao diện người dùng](#5-thiết-kế-giao-diện-người-dùng)
6. [Đặc tả API và sơ đồ tuần tự tương tác](#6-đặc-tả-api-và-sơ-đồ-tuần-tự-tương-tác)

## 1. Bảng đánh giá thành viên

| MSSV | Họ tên | Phần được giao trong PA03 | % đóng góp (tối đa 100%) | Chữ ký |
|---|---|---|---|---|
| 24120218 | Nguyễn Đức Quân | Baseline yêu cầu, kiến trúc, User/Auth, duyệt và nộp | Chờ xác nhận | |
| 24120486 | Trần Nhật Trường | ERD, dữ liệu nội dung, API nội dung và quản trị | Chờ xác nhận | |
| 24120245 | Trần Lê Đức Việt | Giao diện, xuất HTML và kiểm tra hiển thị | Chờ xác nhận | |
| 24120205 | Trần Văn Nguyên | Mô hình quan niệm, dữ liệu và API tương tác, tổng hợp Markdown | Chờ xác nhận | |

*Ghi chú: Tỷ lệ % đóng góp thực tế (tối đa 100% mỗi thành viên) sẽ được cả 4 thành viên thống nhất và ký xác nhận trước khi chốt bản nộp PA03.*

## 2. Mô hình quan niệm

*(Gói công việc D02 — Trần Văn Nguyên)*

Một tài khoản có thể đồng thời là tác giả của bài này và độc giả của bài khác. Khách có thể đọc bài công khai mà không cần tài khoản. Quyền quản trị là vai trò của tài khoản (BR-01). Sơ đồ dưới đây biểu diễn các thực thể ngữ nghĩa cốt lõi và bội số nghiệp vụ của hệ thống.

```mermaid
classDiagram
    class ThanhVien["Thành viên"] {
        Email
        Tên hiển thị
        Hồ sơ cá nhân
        Vai trò
    }
    class BaiViet["Bài viết"] {
        Tiêu đề
        Tóm tắt
        Nội dung Markdown
        Trạng thái xuất bản
        Trạng thái kiểm duyệt
    }
    class Nhan["Nhãn"] {
        Tên nhãn
        Mô tả
        Màu hiển thị
    }
    class ChuoiBai["Chuỗi bài"] {
        Tiêu đề
        Mô tả
    }
    class BinhLuan["Bình luận"] {
        Nội dung
        Trạng thái hiển thị
    }
    class PhieuDanhGia["Phiếu đánh giá"] {
        Giá trị đánh giá
    }
    class LuotLuu["Lượt lưu"] {
        Thời điểm lưu
    }
    ThanhVien "1" --> "0..*" BaiViet : viết
    ThanhVien "1" --> "0..*" ChuoiBai : biên soạn
    BaiViet "0..*" -- "0..5" Nhan : gắn nhãn
    ChuoiBai "0..*" -- "0..*" BaiViet : chứa theo thứ tự
    ThanhVien "1" --> "0..*" BinhLuan : viết
    BaiViet "1" --> "0..*" BinhLuan : có thảo luận
    BinhLuan "0..1" <-- "0..*" BinhLuan : reply tới bình luận gốc
    ThanhVien "1" --> "0..*" PhieuDanhGia : chọn mức đánh giá
    BaiViet "1" --> "0..*" PhieuDanhGia : nhận đánh giá
    ThanhVien "1" --> "0..*" LuotLuu : đánh dấu để đọc lại
    BaiViet "1" --> "0..*" LuotLuu : được lưu
```

### Quy ước đọc mô hình và ràng buộc nghiệp vụ

Trong các quan hệ trên, bội số đứng cạnh một thực thể mô tả số lượng thực thể ở phía đối diện mà một thực thể có thể liên kết. Các ràng buộc sau là quy tắc nghiệp vụ, không phải chi tiết cài đặt bảng:

| Quan hệ | Cardinality | Ràng buộc cần giữ khi triển khai |
|---|---:|---|
| Thành viên – Bài viết | `1 – 0..*` | Mỗi bài có đúng một tác giả; chỉ owner được sửa, xóa hoặc đổi trạng thái. |
| Thành viên – Chuỗi bài | `1 – 0..*` | Mỗi Series có đúng một owner; chỉ owner quản lý Series. |
| Bài viết – Nhãn | `0..* – 0..5` | Một Tag dùng được cho nhiều bài; mỗi bài tối đa 5 Tag. |
| Chuỗi bài – Bài viết | `0..* – 0..*` | Chỉ bài Published của cùng tác giả được thêm; quan hệ có thuộc tính nghiệp vụ `position`. |
| Bài viết – Bình luận | `1 – 0..*` | Chỉ bài Published, không hidden và chưa xóa mới nhận bình luận công khai. |
| Bình luận – Bình luận | `1 gốc – 0..* reply` | Reply có tối đa một parent, parent phải là bình luận gốc cùng bài; không cho cấp 3. |
| Thành viên – Vote – Bài viết | `tối đa 1/cặp` | Một user có tối đa một vote trên một bài; vote có thể đổi hoặc hủy. |
| Thành viên – Lượt lưu – Bài viết | `tối đa 1/cặp` | Một user có tối đa một bookmark trên một bài; trạng thái lưu thuộc riêng user đó. |

Mô hình không biểu diễn `Admin` như một thực thể riêng vì Admin là vai trò của `Thành viên`. Tương tự, `Search`, `Upload` và `Nginx` là chức năng/thành phần hệ thống, không phải thực thể nghiệp vụ được lưu trong mô hình quan niệm.

**Phân biệt mô hình quan niệm với ERD vật lý (Mục 4.1):**

- **Biểu diễn quan hệ nhiều–nhiều:** Mô hình quan niệm thể hiện trực tiếp quan hệ nghiệp vụ `Bài viết — Nhãn` (`0..*` – `0..5`) và `Chuỗi bài — Bài viết` (`0..*` – `0..*`). Khi ánh xạ vật lý, quan hệ đầu tiên tách thành `article_tags`; quan hệ thứ hai tách thành `series_articles` và giữ thuộc tính `position`.
- **Ẩn chi tiết cài đặt CSDL:** Mô hình chỉ giữ thuộc tính ngữ nghĩa để thống nhất nghiệp vụ, chưa đưa vào khóa chính tự tăng (`id`), khóa ngoại (`author_id`, `user_id`, `article_id`, `parent_id`), cột phục vụ kỹ thuật (`password_hash`, `slug`, `normalized_name`, `created_at`, `updated_at`, `deleted_at`) hay kiểu dữ liệu PostgreSQL và chỉ mục.
- **Vai trò khác nhau:** Mô hình quan niệm chốt phạm vi thực thể và quy tắc nghiệp vụ (`BR-01` đến `BR-10`); ERD và đặc tả ở Mục 4 ánh xạ trực tiếp xuống 9 bảng ORM trong PostgreSQL 15. Các unique constraint, index, FK và kiểu dữ liệu chỉ được chốt ở ERD/schema vật lý.

**Các quy tắc nghiệp vụ gắn với mô hình:**

- **Tài khoản và vai trò:** Tài khoản đăng ký mới mặc định là Thành viên; quyền Quản trị viên chỉ được cấp từ cấu hình quản trị, không tự chọn qua giao diện đăng ký hoặc sửa hồ sơ (BR-01).
- **Bài viết và chuỗi bài:** Mỗi bài và mỗi chuỗi có đúng một tác giả. Tác giả chỉ thêm bài đã xuất bản của mình vào chuỗi. Khi bài trở về nháp, hệ thống giữ vị trí để khôi phục thứ tự khi xuất bản lại. Chỉ các bài còn công khai xuất hiện với độc giả (BR-02, BR-03, BR-07, BR-08).
- **Nhãn phân loại:** Mỗi bài có từ 0 đến 5 nhãn. Một nhãn có thể dùng lại trên nhiều bài. Tên nhãn được chuẩn hóa để tránh hai nhãn chỉ khác chữ hoa/thường hoặc khoảng trắng (BR-04, BR-10).
- **Bình luận hai cấp:** Mỗi bình luận thuộc một thành viên và một bài. Bình luận gốc có thể có nhiều trả lời. Mỗi trả lời có đúng một cha là bình luận gốc của cùng bài và kết thúc luồng ở cấp hai (BR-06).
- **Đánh giá và lưu bài:** Với cùng cặp thành viên–bài viết có tối đa một phiếu đánh giá và một lượt lưu. Hai hành động độc lập. Chỉ phiếu đánh giá đóng góp vào điểm công khai, còn danh sách bài đã lưu thuộc riêng từng thành viên (BR-05, BR-09).

Các quy tắc về quyền và vòng đời được lấy từ ADR-0001: Draft chỉ owner xem; bài xóa và bình luận xóa đều được xử lý theo logical delete; bài trong Series có thể giữ `position` khi tạm chuyển về Draft; vote dùng `value = 0` để hủy và bookmark dùng `saved: boolean` như trạng thái đích. Những chi tiết này sẽ được ánh xạ thành constraint/service ở ERD và thiết kế API, không biến mô hình quan niệm thành mô hình bảng.

## 3. Thiết kế kiến trúc

*(Gói công việc D03 — Nguyễn Đức Quân)*

Kiến trúc mục tiêu dùng ba tầng và Nginx làm cổng vào ở Demo/Release:

```mermaid
flowchart TB
    B[Browser]
    N[Nginx<br/>Reverse Proxy]
    F[Next.js 16<br/>Frontend Web]
    R[FastAPI v1<br/>Router + Schemas]
    S[Services<br/>Business Rules + Ownership]
    D[SQLAlchemy<br/>Models + Session]
    P[(PostgreSQL 15)]
    U[(Uploads Volume)]
    B --> N
    N -->|/| F
    N -->|/api| R
    R --> S --> D --> P
    S --> U
```

### 3.1. Cây phân rã module

```text
DevConnect
├── Frontend · Next.js 16 / React / TypeScript
│   ├── app/                 route, layout, loading, error, not-found
│   ├── components/          UI component dùng lại
│   ├── features/
│   │   ├── auth/            register, login, profile, session
│   │   ├── articles/        home, detail, editor, dashboard, search
│   │   ├── series/          list, detail, reorder
│   │   ├── interactions/    comments, votes, bookmarks
│   │   └── admin/           moderation, tag management
│   ├── lib/                 API client, auth client, renderer helper
│   ├── types/               API/domain types
│   └── public/              asset tĩnh
├── Backend · FastAPI / Python 3.11
│   ├── api/v1/endpoints/    HTTP router và dependency
│   ├── schemas/             Pydantic request/query/response
│   ├── services/            use case, BR, ownership, transaction
│   ├── models/              SQLAlchemy ORM và constraints
│   ├── core/                config, security, errors, logging
│   ├── db/                  engine, session, Base
│   └── main.py              app, middleware, router registration
├── migrations/              Alembic revisions
├── tests/                   unit/API/security tests
└── PostgreSQL 15            persistent data and constraints
```

### 3.2. Boundary và quy tắc phụ thuộc

```text
HTTP Request
    ↓
Endpoint/Router → Pydantic Schema/Dependency → Service → Model/DB → PostgreSQL
       ↑                                                ↓
HTTP Response ← Response Schema ← Domain result / AppError
```

- Router chỉ parse HTTP, gọi dependency/schema/service và map response; không viết SQLAlchemy query hoặc ownership logic.
- Schema kiểm tra kiểu, độ dài và contract; không truy cập database.
- Service thực thi BR-01…BR-10, public predicate, role/ownership và transaction.
- Model khai báo entity, FK, unique/check/index; migration được quản lý bằng Alembic.
- Frontend chỉ hiển thị và gửi request; ẩn nút không thay thế authorization backend.

### 3.3. Luồng request và bảo mật

1. Browser gọi Frontend hoặc `/api/*`; Nginx route request trong Demo/Release.
2. Frontend gọi REST JSON và đính JWT cho protected endpoint.
3. FastAPI validate path/query/body và xác định `current_user`.
4. Service kiểm tra active user, role, ownership và điều kiện public.
5. Service chạy transaction; lỗi thì rollback, thành công mới trả response.
6. Backend ghi request ID, method, path, status và thời gian; không ghi token/password/nội dung nhạy cảm.

Các kiểm soát chính gồm Argon2 password hash, JWT có thời hạn, functional unique index `LOWER(email)`, public predicate `PUBLISHED ∧ not hidden ∧ not deleted`, sanitize nội dung, upload PNG/JPEG/WebP ≤5 MB, unique vote/bookmark và audit moderation. Chi tiết quyết định nằm trong [ADR-0001](adr/0001-pa03-baseline-decisions.md).

### 3.4. Triển khai và hiện trạng

Development có thể chạy Frontend, Backend và PostgreSQL bằng Docker Compose với volume cho database/uploads. Demo/Release phải thêm Nginx, migration, healthcheck và secret thật; không dùng bind mount hot-reload hoặc secret mặc định.

`develop@4a131b4` mới có model, response contract, security helper, health router và frontend scaffold. Kiến trúc trên là thiết kế mục tiêu, không phải tuyên bố các module nghiệp vụ đã triển khai. Health hiện cần được nâng cấp để kiểm tra PostgreSQL và trả `503` khi DB lỗi theo ADR-0001.

### 3.5. Truy vết D03

| Thành phần kiến trúc | Truy vết |
|---|---|
| Frontend/features và responsive boundary | US-01…US-11, NFR-08/09 |
| Router → Schema → Service → Model | NFR-04/06/10, BR-01…BR-10 |
| JWT, role, ownership, public predicate | BR-01/02/03/07/08, NFR-03/04 |
| Sanitization và upload validation | US-05/06/07, NFR-05 |
| Pagination và response envelope | US-01/02/03, NFR-02 |
| Nginx, health, volume, backup | NFR-07/12 |
| Request ID, moderation audit, CI/test gate | NFR-10/11 và Definition of Done |

## 4. Thiết kế dữ liệu

### 4.1. Sơ đồ dữ liệu

Sơ đồ dưới đây thể hiện chín bảng ORM. Mỗi đường nối tương ứng với một khóa ngoại. Các cặp khóa ở hai bảng liên kết biểu diễn quan hệ nhiều–nhiều của mục 2.

```mermaid
erDiagram
    users ||--o{ articles : author_id
    users ||--o{ series : author_id
    articles ||--o{ article_tags : article_id
    tags ||--o{ article_tags : tag_id
    series ||--o{ series_articles : series_id
    articles ||--o{ series_articles : article_id
    users ||--o{ comments : user_id
    articles ||--o{ comments : article_id
    comments |o--o{ comments : parent_id
    users ||--o{ votes : user_id
    articles ||--o{ votes : article_id
    users ||--o{ bookmarks : user_id
    articles ||--o{ bookmarks : article_id
```

### 4.2. Đặc tả dữ liệu tương tác

*(Gói công việc D06 — Trần Văn Nguyên)*

Kiểu dữ liệu dưới đây dùng tên PostgreSQL. PK là khóa chính, FK là khóa ngoại. Tất cả FK trong ba bảng đều có chỉ mục (`index=True`) và khai báo `ON DELETE CASCADE` khi bản ghi đích bị xóa vật lý (đảm bảo toàn vẹn tham chiếu theo `NFR-06`). Việc tác giả xóa bài theo nghiệp vụ chỉ đặt `articles.deleted_at`; các tương tác còn lưu được lọc theo quyền hiển thị của bài (`BR-07`).

**Bình luận · `comments`** *(Áp dụng `BR-06`, `NFR-06`, ADR-0001 #2)*

| Cột | Kiểu | Cho NULL | Ràng buộc khóa / giá trị mặc định | Ý nghĩa |
|---|---|---|---|---|
| id | INTEGER | Không | PK, tự tăng | Định danh bình luận. |
| article_id | INTEGER | Không | FK → `articles.id` (`ON DELETE CASCADE`), có index | Bài đang thảo luận. |
| user_id | INTEGER | Không | FK → `users.id` (`ON DELETE CASCADE`), có index | Thành viên gửi bình luận. |
| parent_id | INTEGER | Có | FK → `comments.id` (`ON DELETE CASCADE`), có index, mặc định `NULL` | `NULL` cho bình luận gốc (cấp 1). Với trả lời (cấp 2), trỏ tới bình luận gốc cùng bài. |
| content | TEXT | Không | Không rỗng sau `trim()`; tối đa 2.000 ký tự theo ADR-0001 | Nội dung văn bản thuần của bình luận. |
| is_deleted | BOOLEAN | Không | Mặc định `false` (`server_default="false"`) | Đánh dấu bình luận đã xóa; giữ cấu trúc các trả lời. |
| created_at | TIMESTAMPTZ | Không | Mặc định `now()` | Thời điểm đăng. |
| updated_at | TIMESTAMPTZ | Không | Mặc định `now()` khi tạo; SQLAlchemy tự cập nhật `now()` khi sửa | Thời điểm cập nhật gần nhất. |

- **Ràng buộc nghiệp vụ (`BR-06`):** FK tự tham chiếu chỉ đảm bảo bình luận cha tồn tại. Tầng service bắt buộc kiểm tra đồng thời: cha thuộc cùng `article_id`, có `parent_id IS NULL` (chặn trả lời cấp 3) và `is_deleted = false`. Mọi yêu cầu vượt quá 2 cấp bị từ chối trước khi ghi (`400`).
- **Xóa bình luận và đồng thời:** Mọi thao tác xóa đều đặt `is_deleted = true`, ẩn nội dung cũ và trả nhãn `"Bình luận đã bị xóa"`; nếu là bình luận gốc thì các reply vẫn giữ vị trí. Service phải tuần tự hóa bước khóa/kiểm tra parent và ghi dữ liệu để không phát sinh reply hợp lệ đồng thời với thao tác xóa. [Mô hình Comment](../backend/app/models/comment.py) · [Quyết định D01](adr/0001-pa03-baseline-decisions.md)

**Phiếu đánh giá · `votes`** *(Áp dụng `BR-05`, `BR-09`, `NFR-06`)*

| Cột | Kiểu | Cho NULL | Ràng buộc khóa / giá trị mặc định | Ý nghĩa |
|---|---|---|---|---|
| id | INTEGER | Không | PK, tự tăng | Định danh phiếu. |
| user_id | INTEGER | Không | FK → `users.id` (`ON DELETE CASCADE`), có index, thuộc `uq_votes_user_article` | Người đánh giá. |
| article_id | INTEGER | Không | FK → `articles.id` (`ON DELETE CASCADE`), có index, thuộc `uq_votes_user_article` | Bài nhận phiếu. |
| value | SMALLINT | Không | `CHECK (value IN (1, -1))` (`ck_votes_valid_vote_value` theo quy ước đặt tên ORM) | Mức đánh giá: `-1` (downvote) hoặc `+1` (upvote). |
| created_at | TIMESTAMPTZ | Không | Mặc định `now()` | Thời điểm tạo phiếu. |
| updated_at | TIMESTAMPTZ | Không | Mặc định `now()` khi tạo; SQLAlchemy tự cập nhật `now()` khi sửa | Thời điểm đổi lựa chọn. |

- **Chống trùng và đổi/hủy phiếu (`BR-05`):** Ràng buộc duy nhất `uq_votes_user_article` bảo vệ cặp `(user_id, article_id)` ở mức PostgreSQL. Đổi lựa chọn cập nhật trực tiếp cột `value` trên bản ghi hiện có; hủy phiếu xóa bản ghi đó khỏi bảng `votes`. Giá trị `0` chỉ dùng ở hợp đồng API để biểu thị lệnh hủy, không lưu trong CSDL. *(Lưu ý đồng bộ tên constraint `ck_votes_valid_vote_value` trong ORM với tên `ck_votes_value` trong tài liệu thiết kế hệ thống khi tạo Alembic migration.)*
- **Tính điểm công khai (`BR-09`):** Điểm của bài viết được tính trực tiếp bằng `COALESCE(SUM(value), 0)` trên bảng `votes` tại thời điểm truy vấn (không lưu trùng lặp ở bảng `articles` để tránh lệch dữ liệu). Ví dụ: đổi phiếu từ `+1` sang `-1` làm điểm giảm 2; hủy phiếu `-1` làm điểm tăng 1. [Mô hình Vote](../backend/app/models/vote.py)

**Bài đã lưu · `bookmarks`** *(Áp dụng `BR-05`, `NFR-06`)*

| Cột | Kiểu | Cho NULL | Ràng buộc khóa / giá trị mặc định | Ý nghĩa |
|---|---|---|---|---|
| id | INTEGER | Không | PK, tự tăng | Định danh lượt lưu. |
| user_id | INTEGER | Không | FK → `users.id` (`ON DELETE CASCADE`), có index, thuộc `uq_bookmarks_user_article` | Chủ danh sách cá nhân. |
| article_id | INTEGER | Không | FK → `articles.id` (`ON DELETE CASCADE`), có index, thuộc `uq_bookmarks_user_article` | Bài được đánh dấu. |
| created_at | TIMESTAMPTZ | Không | Mặc định `now()` | Thời điểm lưu, dùng sắp xếp danh sách cá nhân mới nhất trước. |

- **Chống trùng và phạm vi cá nhân (`BR-05`):** Ràng buộc duy nhất `uq_bookmarks_user_article` trên `(user_id, article_id)` ngăn lưu trùng cùng một bài cho cùng người dùng; nhiều thành viên khác nhau vẫn có thể cùng lưu một bài. Bỏ lưu xóa đúng dòng khớp cặp `(user_id, article_id)` của người gọi lấy từ JWT. Bảng không lưu `updated_at` vì lượt lưu chỉ tạo hoặc xóa. [Mô hình Bookmark](../backend/app/models/bookmark.py) · [Khai báo timestamp](../backend/app/db/base.py)

### 4.3. Đặc tả các bảng còn lại

Bảng sau tóm tắt đầu vào D04, D05 và D07 đang có trong repo. Ký hiệu `?` chỉ cột cho phép NULL. Các cột còn lại bắt buộc có giá trị. Mỗi `id` đơn là INTEGER tự tăng. Dấu bằng chỉ giá trị mặc định.

| Bảng | Cột và kiểu dữ liệu | Ý nghĩa và ràng buộc |
|---|---|---|
| users | id, email VARCHAR(255), username VARCHAR(64), password_hash VARCHAR(255), full_name VARCHAR(120)?, bio TEXT?, avatar_url VARCHAR(500)?, role VARCHAR(16)=USER, is_active BOOLEAN=true, created_at/updated_at TIMESTAMPTZ | Khóa chính id. Email và username duy nhất. Mật khẩu lưu bản băm. CHECK role giới hạn USER/ADMIN, tài khoản đăng ký nhận USER (BR-01). ORM hiện unique trên email gốc. D01 yêu cầu chuẩn hóa và bổ sung unique index trên LOWER(email). |
| articles | id, author_id INTEGER, title VARCHAR(255), slug VARCHAR(280), summary VARCHAR(500)?, content_markdown TEXT, cover_image_url VARCHAR(500)?, status VARCHAR(16)=DRAFT, is_hidden BOOLEAN=false, view_count INTEGER=0, published_at/deleted_at TIMESTAMPTZ?, created_at/updated_at TIMESTAMPTZ | Tác giả tham chiếu users.id. Slug duy nhất, trạng thái DRAFT hoặc PUBLISHED. Cờ ẩn và thời điểm xóa độc lập với trạng thái xuất bản (BR-02/03/07). |
| tags | id, name VARCHAR(64), normalized_name VARCHAR(64), slug VARCHAR(80), description VARCHAR(255)?, color_hex VARCHAR(16)=#3B82F6, created_at TIMESTAMPTZ | Tên hiển thị, tên chuẩn hóa và đường dẫn của nhãn. normalized_name và slug đều duy nhất (BR-10). |
| article_tags | article_id INTEGER, tag_id INTEGER | PK ghép. FK lần lượt tới articles.id và tags.id. Cặp liên kết duy nhất. Service kiểm tra tối đa 5 nhãn/bài (BR-04). |
| series | id, author_id INTEGER, title VARCHAR(255), slug VARCHAR(280), description TEXT?, created_at/updated_at TIMESTAMPTZ | Tác giả tham chiếu users.id. Slug duy nhất. |
| series_articles | series_id INTEGER, article_id INTEGER, position INTEGER | PK ghép hai FK tới series.id và articles.id. UNIQUE(series_id, position). Service xác minh chủ sở hữu và trạng thái bài khi thêm (BR-08). |

Các timestamp tạo/cập nhật có mặc định now() như trong mục 4.2. Mọi FK ở sáu bảng trên cũng có cascade khi xóa vật lý. Ví dụ xóa một nhãn chỉ xóa các dòng liên kết nhãn với bài. [Các lớp ORM](../backend/app/models) · [Thiết kế schema và ràng buộc dự kiến](SYSTEM_DESIGN.md)

## 5. Thiết kế giao diện người dùng

Nội dung tổng hợp từ đặc tả giao diện hiện có để ghép báo cáo D12. Việt phụ trách bàn giao D08. Ba thao tác tương tác đều bắt đầu ở trang chi tiết bài. Khách được đưa tới đăng nhập với tham số `next` để quay về đúng bài.

| Người dùng / màn hình | Luồng sử dụng | Liên hệ yêu cầu |
|---|---|---|
| Khách · Trang chủ, tìm kiếm, chi tiết | Mở danh sách → tìm tiêu đề hoặc lọc nhãn → mở bài → đọc Markdown, chuỗi và bình luận. | US-01, US-02, US-08 |
| Thành viên · Bài viết, bài đã lưu | Lưu bài → mở danh sách cá nhân → bỏ lưu. Trên bài, chọn/đổi/hủy vote, gửi bình luận gốc hoặc trả lời. Nút và điểm phản ánh kết quả API. | US-03, US-04, US-05 |
| Thành viên · Đăng nhập, hồ sơ | Đăng ký hoặc đăng nhập → quay lại trang đích → xem/sửa hồ sơ. | US-11 |
| Tác giả · Trình soạn thảo, dashboard, quản lý chuỗi | Viết Markdown và chèn ảnh → lưu nháp/xuất bản → quản lý bài của mình → thêm bài vào chuỗi theo thứ tự. | US-06, US-07, US-08 |
| Quản trị viên · Bài viết, nhãn | Lọc bài để kiểm duyệt → xác nhận ẩn/hiện/xóa. Tạo/sửa/xóa nhãn với kiểm tra trùng và cảnh báo ảnh hưởng. | US-09, US-10 |

Trên màn hình bài đã lưu, trạng thái rỗng dẫn về khám phá bài. Với bài đã mất quyền hiển thị, chỉ hiện thông báo “Bài viết không còn khả dụng” và thao tác bỏ lưu. Form bình luận giữ nội dung khi API trả lỗi. Đặc tả giao diện quy định thao tác bàn phím, trạng thái chờ/lỗi và ba kích thước 375, 768, 1440 px. [Đặc tả màn hình và luồng](DevConnect-Frontend-Specs.md) · [Prototype hiện có](prototype/devconnect-prototype.html)

## 6. Đặc tả API và sơ đồ tuần tự tương tác

*(Gói công việc D09 — Trần Văn Nguyên)*

### 6.1. Quy ước hợp đồng

Các đường dẫn dưới đây nối sau `/api/v1`. Router ở phiên bản đối chiếu chỉ đăng ký health; bảng này là contract thiết kế để frontend và backend bàn giao, không phải bằng chứng endpoint đã triển khai. Tên trường phản hồi chi tiết, cách phân trang luồng bình luận và cách truyền trạng thái đã thống nhất theo ADR-0001. Danh tính người thao tác lấy từ Bearer JWT. Mọi truy vấn bài công khai cùng áp dụng `status='PUBLISHED' AND is_hidden=false AND deleted_at IS NULL` (`BR-07`). Quyền tác giả xem bản nháp qua trang quản lý là luồng riêng.

| Phương thức và đường dẫn | Quyền và dữ liệu gửi | Kết quả thành công | Lỗi đặc thù |
|---|---|---|---|
| `GET /articles/{id}/comments` | Công khai. Query `page`, `page_size`. Đề xuất thêm `parent_id` khi tải các reply của một gốc. | `200`. Một trang bình luận gốc hoặc một trang reply của gốc đã chọn. Sắp xếp theo `created_at` rồi `id` tăng dần. | `404` bài không công khai hoặc cha ngoài bài. `422` tham số sai. |
| `POST /articles/{id}/comments` | Thành viên. JSON gồm `content` và `parent_id` tùy chọn. | `201`. Bình luận vừa tạo với `id`, `parent_id`, `content`, `author`, `created_at`. | `422` rỗng/quá dài. `404` bài hoặc cha không tìm được trong bài. `400` trả lời cấp hai hoặc cha đã bị xóa. |
| `DELETE /comments/{id}` | Tác giả bình luận hoặc Admin kiểm duyệt nội dung vi phạm. Không có body. | `200`. Logical delete, trả `id` và `is_deleted=true`; giữ vị trí gốc và các reply nếu có. | `403` sai chủ sở hữu/quyền. `404` bình luận không tồn tại hoặc ngoài phạm vi nhìn thấy của người gọi. |
| `POST /articles/{id}/vote` | Thành viên. JSON `value` nhận `-1`, `0`, `+1`. | `200`. `user_vote` là lựa chọn sau thao tác (`0` nếu đã hủy), `vote_score` là điểm bài. | `422` giá trị ngoài miền. `404` bài không thể tương tác. |
| `POST /articles/{id}/bookmark` | Thành viên. JSON `saved` kiểu boolean (`true` để lưu, `false` để bỏ), theo trạng thái đích idempotent. | `200`. `article_id` và `saved` sau thao tác. Gửi lại cùng trạng thái cho cùng kết quả. | `422` thiếu/sai kiểu `saved`. `404` khi lưu bài không công khai. |
| `GET /me/bookmarks` | Thành viên. Query `page`, `page_size`. | `200`. Chỉ danh sách của người gọi, mới lưu trước, dùng `id` để phân thứ tự khi trùng thời gian. | `401` JWT hết hạn. `422` tham số sai. |

Mọi thao tác yêu cầu đăng nhập trả `401` khi thiếu hoặc hết hạn token. Với bình luận do người khác viết trên bài công khai, tác giả **bài viết** cũng nhận `403` khi xóa nếu họ thiếu quyền kiểm duyệt. Admin không được dùng đường dẫn bình luận để truy ra Draft của người khác (ADR-0001 #1).

**Bảng mã lỗi chuẩn** (khớp `backend/app/core/exceptions.py` và `backend/app/main.py`, bọc trong `{"success": false, "error": {"code", "message", "details"}}`):

| HTTP | `error.code` | Ngữ cảnh áp dụng trong nhóm tương tác |
|---|---|---|
| `400` | `BUSINESS_RULE_VIOLATION` | Trả lời vào bình luận cấp 2 (`BR-06`) hoặc trả lời bình luận cha đã bị xóa (`is_deleted=true`). |
| `401` | `UNAUTHORIZED` | Thiếu header `Authorization: Bearer ...`, token sai hoặc đã hết hạn. |
| `403` | `FORBIDDEN` | Người gọi xóa bình luận không phải của mình và không có `role = ADMIN` (kể cả tác giả bài viết). |
| `404` | `RESOURCE_NOT_FOUND` | Bài viết không tồn tại/chưa công khai/đã ẩn/đã xóa mềm; bình luận không tồn tại hoặc cha không thuộc cùng bài. |
| `422` | `VALIDATION_ERROR` | `content` rỗng/quá dài, `value` ngoài `{-1, 0, 1}`, thiếu/sai kiểu `saved`, hoặc `page < 1` / `page_size` ngoài `[1, 50]`. |

**Ví dụ dữ liệu trao đổi** (ID và thời gian minh họa).

1. *Tạo bình luận (`POST /api/v1/articles/42/comments`)* — Request: `{"content":"Ví dụ này chạy trên Python nào?","parent_id":null}` → `201 Created`:

```json
{
  "success": true,
  "message": "Đã đăng bình luận",
  "data": {
    "id": 73,
    "parent_id": null,
    "content": "Ví dụ này chạy trên Python nào?",
    "author": {"id": 8, "username": "minh"},
    "created_at": "2026-12-02T09:00:00+07:00"
  }
}
```

2. *Danh sách bình luận gốc (`GET /api/v1/articles/42/comments?page=1&page_size=10`)* → `200 OK`:

```json
{
  "success": true,
  "data": [
    {
      "id": 73,
      "parent_id": null,
      "content": "Bình luận đã bị xóa",
      "is_deleted": true,
      "reply_count": 2,
      "author": null,
      "created_at": "2026-12-02T09:00:00+07:00"
    }
  ],
  "meta": {"page": 1, "page_size": 10, "total_items": 1, "total_pages": 1}
}
```

3. *Danh sách bài đã lưu (`GET /api/v1/me/bookmarks?page=1&page_size=10`)* — minh họa một bài còn công khai và một bài đã mất quyền hiển thị (`article: null`, không rò rỉ tiêu đề/slug/tác giả):

```json
{
  "success": true,
  "data": [
    {
      "article_id": 42,
      "saved_at": "2026-12-02T09:15:00+07:00",
      "article": {"slug": "toi-uu-truy-van-postgresql", "title": "Tối ưu truy vấn PostgreSQL"}
    },
    {
      "article_id": 19,
      "saved_at": "2026-12-01T20:00:00+07:00",
      "article": null
    }
  ],
  "meta": {"page": 1, "page_size": 10, "total_items": 2, "total_pages": 1}
}
```

| Trường hợp | Request | Phần `data` hoặc `error` trong phản hồi |
|---|---|---|
| Trả lời bình luận 73 | `POST /articles/42/comments`, `{"content":"Python 3.11","parent_id":73}` | `201`, bình luận mới có `parent_id = 73`. |
| Gửi trả lời vào bình luận cấp hai | `POST /articles/42/comments` với `parent_id` là ID của reply | `400`, `{"code":"BUSINESS_RULE_VIOLATION","message":"Chỉ hỗ trợ bình luận tối đa hai cấp.","details":null}`. |
| Xóa gốc có trả lời | `DELETE /comments/73` | `200`, `{"id":73,"is_deleted":true}`. Khi đọc lại, gốc ẩn nội dung cũ và tác giả, các reply còn nguyên. |
| Đổi phiếu `+1` thành `-1` khi bài đang có 5 điểm | `POST /articles/42/vote`, `{"value":-1}` | `200`, `{"user_vote":-1,"vote_score":3}`. |
| Hủy phiếu trên | `POST /articles/42/vote`, `{"value":0}` | `200`, `{"user_vote":0,"vote_score":4}` nếu chưa có thao tác khác. |
| Lưu rồi bỏ lưu bài 42 | `POST /articles/42/bookmark`, lần lượt `{"saved":true}` và `{"saved":false}` | `200`, lần lượt `{"article_id":42,"saved":true}` và `{"article_id":42,"saved":false}`. |
| Bỏ lưu bài 19 đã bị ẩn | `POST /articles/19/bookmark`, `{"saved":false}` | `200`, `{"article_id":19,"saved":false}` (dọn danh sách cá nhân mà không tiết lộ metadata bài). |

Danh sách trả `{"success":true,"data":[],"meta":{"page":1,"page_size":10,"total_items":0,"total_pages":0}}` khi rỗng. Mặc định `page=1`, `page_size=10`, tối đa `50` (`NFR-02`). Trang dương vượt phạm vi trả danh sách rỗng và tổng thật. Với `GET /articles/{id}/comments`, khi mở luồng trả lời, UI gửi `?parent_id=73&page=1` để lấy reply theo trang; `total_items` đếm số gốc hoặc số reply trong luồng đã chọn, giữ giới hạn 50 ngay cả khi một gốc có nhiều reply. [Router hiện tại](../backend/app/api/v1/router.py) · [Schema chung](../backend/app/schemas/common.py) · [Bộ xử lý lỗi](../backend/app/main.py)

### 6.2. Bình luận hai cấp

**Luồng đăng bình luận gốc và trả lời (`POST /api/v1/articles/{id}/comments`):**

```mermaid
sequenceDiagram
    autonumber
    participant UI as Trang bài viết
    participant API as CommentRouter
    participant S as InteractionService
    participant DB as PostgreSQL
    UI->>API: POST comments (JWT, content, parent_id)
    API->>S: Chuyển người dùng và dữ liệu hợp lệ
    S->>DB: Đọc bài công khai, kiểm tra cha trong cùng bài
    alt Bài hoặc cha không truy cập được
        S-->>API: Không tìm thấy tài nguyên
        API-->>UI: 404 RESOURCE_NOT_FOUND
    else Cha là reply hoặc đã bị xóa
        S-->>API: Vi phạm điều kiện trả lời (BR-06)
        API-->>UI: 400 BUSINESS_RULE_VIOLATION, giữ nội dung đang soạn
    else Bình luận gốc hoặc trả lời hợp lệ
        S->>DB: Ghi bình luận và commit
        DB-->>S: Bình luận mới, tác giả và thời gian
        S-->>API: Bình luận đã lưu
        API-->>UI: 201 Created, chèn vào đúng luồng
    end
```

**Luồng xóa bình luận (`DELETE /api/v1/comments/{id}`):**

```mermaid
sequenceDiagram
    autonumber
    participant UI as Trang bài viết
    participant API as CommentRouter
    participant S as InteractionService
    participant DB as PostgreSQL
    UI->>API: DELETE /comments/{id} (JWT)
    API->>S: Yêu cầu xóa với current_user
    S->>DB: Đọc bình luận kèm trạng thái bài viết
    alt Không tồn tại hoặc thuộc bài không truy cập được
        S-->>API: Không tìm thấy tài nguyên
        API-->>UI: 404 RESOURCE_NOT_FOUND
    else Không phải tác giả bình luận và không phải Admin
        S-->>API: Từ chối quyền (kể cả tác giả bài viết)
        API-->>UI: 403 FORBIDDEN
    else Đủ quyền xóa
        S->>DB: Khóa/kiểm tra bình luận và parent
        S->>DB: UPDATE comments SET is_deleted=true, ẩn content rồi commit
        S-->>API: {id, is_deleted: true}
        API-->>UI: 200 OK, hiển thị "Bình luận đã bị xóa" và giữ cấu trúc replies
    end
```

Trước khi ghi, backend `trim()` và từ chối nội dung rỗng hoặc dài hơn 2.000 ký tự (`422`). UI và schema phải dùng cùng giới hạn này. Nội dung bình luận được hiển thị dưới dạng văn bản thuần an toàn (`NFR-05`). Khi xóa gốc có trả lời, phản hồi đọc lại phải che cả nội dung cũ và thông tin tác giả của bình luận gốc đã xóa.

### 6.3. Đánh giá bài viết

```mermaid
sequenceDiagram
    autonumber
    participant UI as Nút đánh giá
    participant API as VoteRouter
    participant S as InteractionService
    participant DB as PostgreSQL
    UI->>API: POST vote (JWT, value)
    API->>S: Đặt lựa chọn cho người gọi
    S->>DB: Mở giao dịch và kiểm tra bài công khai
    alt Bài không tồn tại hoặc không công khai
        S-->>API: Không tìm thấy tài nguyên
        API-->>UI: 404 RESOURCE_NOT_FOUND
    else Bài công khai hợp lệ
        alt value bằng 0
            S->>DB: Xóa phiếu của người gọi nếu có
        else value bằng +1 hoặc -1
            S->>DB: Thêm hoặc cập nhật theo khóa (user_id, article_id)
        end
        S->>DB: Tính COALESCE(SUM(value), 0) của bài rồi commit
        S-->>API: Lựa chọn và điểm sau thao tác
        API-->>UI: 200 OK, cập nhật nút và điểm
    end
```

Theo ADR-0001, UI gửi `value=0` để hủy vote, còn server hiểu mỗi request là trạng thái đích (idempotent). Gửi lại một request `+1` do mất phản hồi vẫn giữ một phiếu `+1`; hủy khi chưa có phiếu trả `200` với `user_vote=0`. Service dùng upsert theo khóa duy nhất `uq_votes_user_article`, tính điểm trong giao dịch và chỉ trả thành công sau commit.

### 6.4. Lưu và bỏ lưu bài

```mermaid
sequenceDiagram
    autonumber
    participant UI as Bài viết hoặc danh sách đã lưu
    participant API as BookmarkRouter
    participant S as InteractionService
    participant DB as PostgreSQL
    UI->>API: POST bookmark (JWT, saved)
    API->>S: Đặt trạng thái lưu cho người gọi
    alt saved là true
        S->>DB: Kiểm tra bài công khai
        alt Bài không công khai
            S-->>API: Không tìm thấy tài nguyên
            API-->>UI: 404 RESOURCE_NOT_FOUND
        else Bài công khai
            S->>DB: Thêm theo (user_id, article_id), bỏ qua nếu đã tồn tại
            DB-->>S: Hoàn tất giao dịch
            S-->>API: {article_id, saved: true}
            API-->>UI: 200 OK, cập nhật nút lưu
        end
    else saved là false
        S->>DB: Xóa theo (user_id, article_id) nếu có rồi commit
        S-->>API: {article_id, saved: false}
        API-->>UI: 200 OK, cập nhật nút lưu
    end
    UI->>API: GET me/bookmarks (JWT, page, page_size)
    API->>S: Lấy trang của người gọi
    S->>DB: Đọc bookmark cá nhân và lọc metadata bài theo BR-07
    S-->>API: Các mục đã lưu và tổng số
    API-->>UI: 200 OK, danh sách và meta
```

UC-03 yêu cầu thao tác lưu lặp lại an toàn. Body `saved` là trạng thái đích của route `POST` theo ADR-0001. Khi lưu (`saved=true`), chèn có xử lý xung đột dựa trên khóa duy nhất `uq_bookmarks_user_article`. Khi bỏ lưu (`saved=false`), xóa theo cặp chủ sở hữu–bài viết và trả `200` ngay cả khi quan hệ đã mất. Cách này cho phép dọn bài đã bị ẩn/xóa khỏi danh sách mà không tiết lộ tiêu đề, slug, tác giả hoặc nội dung.

### 6.5. Truy vết và điểm cần hoàn thiện

| Chức năng | Yêu cầu và quy tắc | Dấu hiệu thiết kế đáp ứng |
|---|---|---|
| Bookmark | US-03 / UC-03 / F-BOOKMARK-01 · BR-05 · NFR-02, 04, 06 | Khóa duy nhất `uq_bookmarks_user_article`, danh sách theo JWT, phân trang chuẩn 10/50 và tách rõ lưu với bỏ lưu. |
| Vote | US-04 / UC-04 / F-VOTE-01 · BR-05, 09 · NFR-04, 06, 11 | Một phiếu cho một cặp (`uq_votes_user_article`), đổi/hủy trong giao dịch, điểm tính động từ `SUM(value)`. Log method, path, status, thời gian và request ID, loại token khỏi log. |
| Bình luận | US-05 / UC-05 / F-CMT-01 · BR-06 · NFR-04, 05, 06, 09 | Kiểm tra cha 2 cấp và quyền xóa ở service, hiển thị văn bản an toàn, báo lỗi cạnh ô nhập và giữ nội dung người dùng. |

**Các điểm cần hoàn thiện trước khi đóng gói bản nộp PA03 (D12 → D11/D13/D14):**

1. Quân và Trường peer-review ADR-0001, xác nhận vote/bookmark idempotent, comment tối đa 2.000 ký tự và logical delete thống nhất.
2. Ghép đầy đủ bàn giao của các thành viên vào Mục 3 (`D03`), Mục 4.1 & 4.3 (`D04`, `D05`, `D07`), Mục 5 (`D08`) và danh mục API (`D10`), đồng thời chốt `% đóng góp` thực tế tại Mục 1.
3. Khi chuyển sang bản nộp độc lập `1 MD + 1 HTML`, gỡ bảng theo dõi bàn giao nội bộ đầu tài liệu và thay các liên kết tương đối trỏ ra ngoài file thành tên tài liệu tham chiếu để không phát sinh link hỏng khi mở trên máy khác.

