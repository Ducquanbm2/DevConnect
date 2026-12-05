# DEVCONNECT — TÀI LIỆU THIẾT KẾ PHẦN MỀM

**Môn học:** Nhập môn Công nghệ Phần mềm<br>
**Bài thực hành:** PA03 — Design Report<br>
**Phiên bản:** 1.1<br>
**Ngày hoàn thiện:** 05/12/2026<br>
**Nhóm:** 24120218 — 24120486 — 24120245 — 24120205

DevConnect là nền tảng chia sẻ bài viết kỹ thuật bằng Markdown, hỗ trợ tìm kiếm, chuỗi bài học tập, bình luận hai cấp, đánh giá, lưu bài và kiểm duyệt. Báo cáo chuyển các yêu cầu US-01…US-11 thành mô hình nghiệp vụ, kiến trúc, thiết kế lưu trữ, giao diện và hợp đồng API để nhóm triển khai thống nhất.

Phạm vi tài liệu là **thiết kế mục tiêu của phiên bản 1.0**. Chín bảng nghiệp vụ được đối chiếu với scaffold SQLAlchemy hiện có; bảng metadata ảnh và các thay đổi constraint được mô tả rõ là thiết kế bổ sung cho giai đoạn cài đặt. Prototype minh họa giao diện, không được dùng làm chứng cứ hệ thống nghiệp vụ đã chạy hoặc đạt NFR hiệu năng.

## Mục lục

1. [Bảng đánh giá thành viên](#1-bang-danh-gia-thanh-vien)
2. [Mô hình quan niệm](#2-mo-hinh-quan-niem)
3. [Thiết kế kiến trúc](#3-thiet-ke-kien-truc)
4. [Thiết kế dữ liệu](#4-thiet-ke-du-lieu)
5. [Thiết kế giao diện người dùng](#5-thiet-ke-giao-dien-nguoi-dung)
6. [Thiết kế xử lý và giao tiếp API](#6-thiet-ke-xu-ly-va-giao-tiep-api)
7. [Truy vết và tiêu chí kiểm chứng thiết kế](#7-truy-vet-va-tieu-chi-kiem-chung-thiet-ke)
8. [Tài liệu tham chiếu](#8-tai-lieu-tham-chieu)

## 1. Bảng đánh giá thành viên

| MSSV | Họ tên | % đóng góp | Chữ ký |
|---|---|---:|---|
| 24120218 | Nguyễn Đức Quân | 25% | |
| 24120486 | Trần Nhật Trường | 25% | |
| 24120245 | Trần Lê Đức Việt | 25% | |
| 24120205 | Trần Văn Nguyên | 25% | |
| **Tổng** | | **100%** | |

Tỷ lệ đóng góp ngang nhau được ghi theo xác nhận của đại diện nhóm khi tổng hợp. Bản điện tử để trống chữ ký, không tạo hoặc sao chép chữ ký thay thành viên.

| Thành viên | Nội dung phụ trách ban đầu và tham gia hoàn thiện |
|---|---|
| Nguyễn Đức Quân | Baseline yêu cầu, kiến trúc, User/Auth, cơ sở dữ liệu, vận hành và kiểm tra tích hợp tài liệu. |
| Trần Nhật Trường | ERD, dữ liệu/API nội dung, Series, Tag, upload, quản trị; rà soát và tích hợp bản nộp. |
| Trần Lê Đức Việt | Screen map, luồng giao diện, prototype, responsive, trạng thái UI và trình bày HTML. |
| Trần Văn Nguyên | Mô hình quan niệm, dữ liệu/API tương tác, sequence, truy vết và tổng hợp thiết kế. |

## 2. Mô hình quan niệm

### 2.1. Phạm vi nghiệp vụ và tác nhân

Khách đọc/tìm bài công khai. Thành viên đăng nhập được lưu bài, vote và thảo luận. Khi tạo nội dung, thành viên đóng vai trò tác giả và chỉ quản lý bài/Series của mình. Admin là một role của tài khoản, có quyền kiểm duyệt bài Published/Hidden và quản lý Tag; không đọc Draft của người khác hoặc sửa nội dung thay tác giả.

Mô hình quan niệm biểu diễn thực thể ngữ nghĩa, thuộc tính nghiệp vụ và quan hệ. Các khóa tự tăng, bảng nối, kiểu PostgreSQL, index và timestamp kỹ thuật được đưa vào thiết kế vật lý ở Mục 4.

```mermaid
---
config:
  layout: layered
  layered:
    edgeRouting: straight
    lineHops: gap
  sequence:
    rightAngles: true
  look: classic
  flowchart:
    curve: linear
---
classDiagram
    class ThanhVien {
        Email
        TenDinhDanh
        TenHienThi
        HoSo
        VaiTro
    }
    class BaiViet {
        TieuDe
        TomTat
        NoiDungMarkdown
        TrangThaiXuatBan
        TrangThaiKiemDuyet
    }
    class Nhan {
        TenNhan
        MauHienThi
        MoTa
    }
    class ChuoiBai {
        TieuDe
        MoTa
        ThuTuBai
    }
    class BinhLuan {
        NoiDungVanBan
        TrangThaiXoa
    }
    class PhieuDanhGia {
        GiaTriUpDown
    }
    class LuotLuu {
        ThoiDiemLuu
    }
    class AnhNoiDung {
        LoaiAnh
        KichThuoc
        ChuSoHuu
    }
    ThanhVien "1" -- "0..*" BaiViet : viet
    ThanhVien "1" -- "0..*" ChuoiBai : quanLy
    BaiViet "0..*" -- "0..5" Nhan : ganNhan
    ChuoiBai "0..*" -- "0..*" BaiViet : chuaTheoThuTu
    ThanhVien "1" -- "0..*" BinhLuan : thaoLuan
    BaiViet "1" -- "0..*" BinhLuan : nhan
    BinhLuan "0..1" -- "0..*" BinhLuan : gocVaTraLoi
    ThanhVien "1" -- "0..*" PhieuDanhGia : danhGia
    BaiViet "1" -- "0..*" PhieuDanhGia : nhanPhieu
    ThanhVien "1" -- "0..*" LuotLuu : luu
    BaiViet "1" -- "0..*" LuotLuu : duocLuu
    ThanhVien "1" -- "0..*" AnhNoiDung : taiLen
    BaiViet "0..1" -- "0..*" AnhNoiDung : suDung
```

**Hình 2.1.** Mô hình quan niệm bằng UML class notation: association nét liền không khẳng định hướng truy cập; bội số tách khỏi chiều đường vẽ. Bội số đặt cạnh một thực thể là số thực thể ở phía đó có thể liên kết với một thực thể ở đầu còn lại. Mỗi phiếu/lượt lưu thuộc đúng một thành viên và một bài; quy tắc tối đa một theo cặp được ghi riêng vì hai đường 1–n không tự thể hiện uniqueness của cặp.

### 2.2. Quy tắc gắn với mô hình

| Mã | Quy tắc và ý nghĩa trong thiết kế |
|---|---|
| BR-01 | Tài khoản mới role USER; Admin chỉ được cấp qua seed/quy trình quản trị ngoài API công khai. |
| BR-02 | Chỉ owner sửa/xóa/chuyển trạng thái nội dung; Admin dùng route moderation riêng. |
| BR-03 | Draft chỉ owner đọc; không xuất hiện trong item, count, search hoặc navigation công khai. |
| BR-04 | Bài có từ 0 đến 5 Tag; không tự tạo Tag bằng tên trong request Article. |
| BR-05 | Tối đa một Vote và một Bookmark cho mỗi cặp user/article, có DB unique constraint. |
| BR-06 | Bình luận gồm gốc và một cấp reply; reply phải cùng bài, cha là gốc chưa xóa. |
| BR-07 | Public khi đồng thời PUBLISHED, is_hidden=false và deleted_at IS NULL. |
| BR-08 | Chỉ thêm mới bài public của cùng tác giả vào Series; giữ liên kết/position khi bài tạm về Draft hoặc Hidden. |
| BR-09 | vote_score=COALESCE(SUM(value),0); API value=0 là hủy, DB không lưu 0. |
| BR-10 | Tag trim/lower để kiểm duy nhất; xóa Tag chỉ gỡ liên kết, không xóa Article. |

Các thao tác tương tác là trạng thái đích: gửi lại vote +1 giữ +1; UI bấm lại nút active gửi 0. Bookmark nhận saved=true/false, retry không tạo bản ghi trùng. Comment bị xóa dùng logical delete, ẩn nội dung/tác giả, giữ replies và không nhận reply mới; tác giả comment hoặc Admin được xóa.

Ảnh local thuộc một owner và tối đa một Article. Trước lần lưu bài đầu tiên, ảnh chưa gắn Article và chỉ owner đọc được. Có thể dùng cùng ảnh nhiều lần trong một bài; muốn dùng cho bài khác phải upload bản riêng. Quy tắc này làm rõ phạm vi ảnh Draft và tránh quan hệ chia sẻ ảnh khó thu hồi quyền trong phiên bản đầu.

## 3. Thiết kế kiến trúc

### 3.1. Kiến trúc Client–Server ba tầng

```mermaid
---
config:
  layout: layered
  layered:
    edgeRouting: straight
    lineHops: gap
  sequence:
    rightAngles: true
  look: classic
  flowchart:
    curve: linear
---
flowchart TB
    B["Browser: giao diện, form, preview"]
    N["Nginx: cổng Demo/Release"]
    F["Tầng trình bày: Next.js 16 / React / TypeScript"]
    R["FastAPI Router + Pydantic schema + Auth dependency"]
    S["Tầng nghiệp vụ: Services / ownership / transaction"]
    M["SQLAlchemy 2.0 / Session / Alembic"]
    D[("Tầng dữ liệu: PostgreSQL 15")]
    U[("Volume ảnh riêng, không public static")]
    B --> N
    N -->|"/"| F
    F -->|"HTTP JSON /api/v1"| R
    N -->|"/api"| R
    R --> S --> M --> D
    S -->|"kiểm quyền đọc / ghi"| U
```

**Hình 3.1.** Kiến trúc ba tầng. Nginx là cổng bắt buộc ở Demo/Release; development có thể gọi port trực tiếp để debug. Frontend không kết nối PostgreSQL và không thay backend quyết định quyền. Trong trình duyệt, API đi qua cùng origin `/api/v1`; địa chỉ nội bộ giữa service được cấu hình qua môi trường.

### 3.2. Cây phân rã hệ thống

```text
DevConnect
├── Presentation: frontend/ (Next.js App Router)
│   ├── src/app/            route, layout, loading, error, not-found
│   ├── src/components/     button, form, dialog, table, pagination
│   ├── src/features/
│   │   ├── auth/           register, login, profile, session
│   │   ├── articles/       feed, search, detail, editor, dashboard
│   │   ├── series/         list, detail, owner editor, navigation
│   │   ├── interactions/   comments, votes, bookmarks
│   │   └── admin/          moderation, tag management
│   ├── src/lib/            API client, render/sanitize, media resolver
│   ├── src/types/          request/response contracts
│   └── public/             asset tĩnh không nhạy cảm
├── Application: backend/
│   ├── app/api/v1/endpoints/  auth, users, articles, uploads, media,
│   │                         tags, series, comments, votes, bookmarks,
│   │                         admin, health
│   ├── app/schemas/        Pydantic request/query/response DTO
│   ├── app/services/       use case, BR, visibility, transaction
│   ├── app/models/         ORM và database constraints
│   ├── app/db/             Base, engine, session
│   ├── app/core/           config, JWT, hash, AppError, audit/log
│   ├── migrations/         Alembic revisions
│   └── tests/              unit và integration API/DB
└── Infrastructure
    ├── PostgreSQL 15 + postgres_data
    ├── uploads_data (private volume, server sinh storage_key)
    ├── Nginx + Docker Compose
    └── CI: lint, tests, frontend typecheck/build, artifact checks
```

### 3.3. Trách nhiệm và điểm đặc biệt

| Thành phần | Trách nhiệm | Quy tắc phụ thuộc |
|---|---|---|
| Router/Controller | Nhận HTTP, parse schema, inject DB/current_user, gọi service và map response | Không viết SQL hoặc ownership trong Router. |
| Schema/DTO | Type, độ dài, enum, trường bắt buộc, cấm extra/server-only field | Không truy vấn database. |
| Service | Business rule, role/owner, public predicate, transaction, audit context | Gọi ORM/session; không import Router. |
| Model/Data access | Bảng, FK, CHECK/unique/index và truy vấn có tham số | Không phụ thuộc FastAPI request. |
| Config/Security | Environment, Argon2, JWT, CORS, giới hạn upload | Secret bắt buộc ngoài development, không log token/password. |
| Frontend API client | Gọi REST, gắn Authorization, map lỗi, bảo toàn form | Không lưu quyết định quyền như nguồn tin cậy. |
| Renderer/media resolver | Markdown gốc → HTML đã sanitize; ảnh Draft tải bằng authenticated fetch/blob | Không fetch URL tùy ý trên server; không JWT trong URL ảnh. |

Áp dụng Client–Server/3-Tier, Controller–Service–Model, DTO và Unit of Work qua SQLAlchemy Session. Một use case chịu trách nhiệm transaction; service con tham gia cùng Session, không tự commit giữa chừng. Không thêm generic repository hoặc event bus khi chưa có nhu cầu. Session scope là một request; migration version hóa schema.

```mermaid
---
config:
  layout: layered
  layered:
    edgeRouting: straight
    lineHops: gap
  sequence:
    rightAngles: true
  look: classic
  flowchart:
    curve: linear
---
classDiagram
    class ArticleRouter {
        createArticle(payload, currentUser)
        updateArticle(id, payload, currentUser)
        readArticle(slug, optionalUser)
    }
    class ArticleWrite {
        title: string
        content_markdown: string
        status: enum
        tag_ids: int[]
    }
    class ArticleService {
        create(db, user, payload)
        update(db, user, id, payload)
        getVisible(db, slug, user)
    }
    class MediaService {
        upload(db, user, file)
        attach(db, user, article, ids)
        authorizeRead(db, user, mediaId)
    }
    class VisibilityPolicy {
        isPublic(article)
        canRead(article, user)
    }
    class SQLAlchemySession {
        begin()
        flush()
        commit()
        rollback()
    }
    ArticleRouter ..> ArticleWrite : validate
    ArticleRouter ..> ArticleService : delegate
    ArticleService ..> VisibilityPolicy
    ArticleService ..> MediaService : bindLocalImages
    ArticleService ..> SQLAlchemySession
    MediaService ..> VisibilityPolicy
    MediaService ..> SQLAlchemySession
```

**Hình 3.2.** Dependency UML là nét đứt, mũi tên mở từ client dùng tới supplier; không biểu diễn ownership/composition. Ví dụ phân lớp use case Article. SeriesService, InteractionService, AuthService và AdminService tuân theo cùng boundary; không dùng sơ đồ lớp thay cho ERD.

### 3.4. Vận hành và bảo mật

Demo dùng Compose, Nginx, database/upload volume bền vững. Migration chạy trước traffic; seed A/B/Admin chỉ ở development/test và chạy lặp lại an toàn. Reset bị chặn ngoài dev/test. Mật khẩu Admin và JWT secret lấy từ môi trường bắt buộc; production không chấp nhận secret mặc định của scaffold.

JWT access token có sub/role/iat/exp; backend kiểm thuật toán cấu hình, hạn token và tài khoản đang active. Refresh token nâng cao ngoài scope v1.0. Input dùng Pydantic và SQLAlchemy parameterized query; output HTML qua allowlist; comment/metadata render text. API trả lỗi chung không lộ SQL, path, token hoặc stack trace.

Health GET /health chạy SELECT 1 với timeout ngắn, trả 200 khi API/DB sẵn sàng, 503 khi DB lỗi. Frontend có health riêng. Log chứa request_id, method, path, status, duration; moderation thêm actor/object/action/result. Trước cập nhật Demo/Release sao lưu cả PostgreSQL và uploads, rồi thực hành restore trên môi trường riêng; đối chiếu bài và ảnh sau khôi phục.

## 4. Thiết kế dữ liệu

### 4.1. Sơ đồ dữ liệu

Thiết kế gồm **9 bảng nghiệp vụ hiện có trong ORM và 1 bảng media_assets bổ sung**, tổng 10 bảng. Ba sơ đồ sau phân nhóm để giữ chữ và quan hệ dễ đọc; USERS/ARTICLES xuất hiện lại để nối các nhóm, không tạo bản sao bảng.

```mermaid
---
config:
  layout: layered
  layered:
    edgeRouting: straight
    lineHops: gap
  sequence:
    rightAngles: true
  look: classic
  flowchart:
    curve: linear
---
erDiagram
    USERS ||..o{ ARTICLES : author_id
    USERS ||..o{ SERIES : author_id
    ARTICLES ||--o{ ARTICLE_TAGS : article_id
    TAGS ||--o{ ARTICLE_TAGS : tag_id
    SERIES ||--o{ SERIES_ARTICLES : series_id
    ARTICLES ||--o{ SERIES_ARTICLES : article_id
    USERS {
        int id PK
        varchar email UK
        varchar username UK
    }
    ARTICLES {
        int id PK
        int author_id FK
        varchar slug UK
        varchar status
        boolean is_hidden
        timestamptz deleted_at
    }
    TAGS {
        int id PK
        varchar normalized_name UK
        varchar slug UK
    }
    ARTICLE_TAGS {
        int article_id PK,FK
        int tag_id PK,FK
    }
    SERIES {
        int id PK
        int author_id FK
        varchar slug UK
    }
    SERIES_ARTICLES {
        int series_id PK,FK
        int article_id PK,FK
        int position
    }
```

**Hình 4.1a.** ERD Crow’s Foot. Nét liền: FK thuộc PK của bảng con (identifying); nét đứt: FK không thuộc PK (non-identifying). Vòng tròn=0, vạch=1, chân quạ=nhiều; tính bắt buộc không quyết định nét liền/đứt. Dữ liệu nội dung. PK ghép ngăn trùng cặp Article–Tag/Series–Article; UNIQUE(series_id, position) ngăn vị trí trùng trong cùng chuỗi.

```mermaid
---
config:
  layout: grid
  layered:
    edgeRouting: straight
    lineHops: gap
  sequence:
    rightAngles: true
  look: classic
  grid:
    curve: linear
    lineHops: gap
    rowGap: 100
    columnGap: 180
    placements:
      USERS: { row: 2, column: 1 }
      ARTICLES: { row: 2, column: 3 }
      COMMENTS: { row: 1, column: 2 }
      VOTES: { row: 2, column: 2 }
      BOOKMARKS: { row: 3, column: 2 }
  flowchart:
    curve: linear
---
erDiagram
    USERS ||..o{ COMMENTS : user_id
    ARTICLES ||..o{ COMMENTS : article_id
    COMMENTS o|..o{ COMMENTS : parent_id
    USERS ||..o{ VOTES : user_id
    ARTICLES ||..o{ VOTES : article_id
    USERS ||..o{ BOOKMARKS : user_id
    ARTICLES ||..o{ BOOKMARKS : article_id
    USERS { int id PK }
    ARTICLES { int id PK }
    COMMENTS {
        int id PK
        int article_id FK
        int user_id FK
        int parent_id FK
        text content
        boolean is_deleted
    }
    VOTES {
        int id PK
        int user_id FK
        int article_id FK
        smallint value
    }
    BOOKMARKS {
        int id PK
        int user_id FK
        int article_id FK
    }
```

**Hình 4.1b.** Dữ liệu tương tác. parent_id cho phép NULL. Hai unique cặp (user_id, article_id) độc lập trên votes và bookmarks.

```mermaid
---
config:
  layout: layered
  layered:
    edgeRouting: straight
    lineHops: gap
  sequence:
    rightAngles: true
  look: classic
  flowchart:
    curve: linear
---
erDiagram
    USERS ||..o{ MEDIA_ASSETS : owner_id
    ARTICLES o|..o{ MEDIA_ASSETS : article_id
    USERS { int id PK }
    ARTICLES { int id PK }
    MEDIA_ASSETS {
        uuid id PK
        int owner_id FK
        int article_id FK
        varchar storage_key UK
        varchar mime_type
        bigint size_bytes
        int width
        int height
        char sha256
        varchar original_filename
        timestamptz created_at
        timestamptz attached_at
    }
```

**Hình 4.1c.** Thiết kế metadata ảnh bổ sung. article_id NULL khi ảnh mới upload; first attach ràng buộc ảnh với một bài của owner. Bytes ảnh nằm trong private volume, PostgreSQL lưu metadata để kiểm quyền và quản lý lifecycle.

### 4.2. Đặc tả dữ liệu

Quy ước: kiểu PostgreSQL; NULL khác chuỗi rỗng; “App / DB” phân biệt SQLAlchemy client default và server_default. Dấu “—” là không có default khai báo. PK INTEGER do server cấp tự tăng; updated_at dùng ORM onupdate, không mặc định coi là DB trigger. Các bảng core có tổng **62 cột và 13 FK** trong source; hai FK của media_assets đưa thiết kế đích lên **15 FK**. CHECK/index bổ sung được ghi riêng, chưa được coi đã migrate vào DB.

<!-- DATA_DICTIONARY -->

### 4.2.10. Bảng media_assets — thiết kế bổ sung

| Thuộc tính | Kiểu PostgreSQL | NULL | Default | Khóa / ràng buộc | Diễn giải |
|---|---|---|---|---|---|
| id | UUID | Không | Server UUID v4 | PK | Định danh ảnh trong URL, không dùng để thay authorization. |
| owner_id | INTEGER | Không | current_user.id | FK users.id; Index | Chủ sở hữu upload; không nhận owner_id từ client. |
| article_id | INTEGER | Có | NULL | FK articles.id; Index | Tối đa một bài dùng ảnh; NULL trước attach đầu tiên. |
| storage_key | VARCHAR(200) | Không | Server sinh | Unique | Đường dẫn tương đối an toàn dưới upload root, không chứa tên client. |
| mime_type | VARCHAR(32) | Không | — | CHECK PNG/JPEG/WebP | MIME đã decode/verify, không chỉ tin header upload. |
| size_bytes | BIGINT | Không | — | CHECK 0 < size_bytes <= 5242880 | Dung lượng file đã kiểm. |
| width | INTEGER | Không | — | CHECK width > 0 | Chiều rộng pixel. |
| height | INTEGER | Không | — | CHECK height > 0 và width*height <= 25000000 | Chặn ảnh giải nén quá lớn. |
| sha256 | CHAR(64) | Không | Server tính | CHECK hex 64 ký tự | Đối chiếu toàn vẹn file, không là public authorization key. |
| original_filename | VARCHAR(255) | Có | NULL | Chỉ metadata | Tên client đã loại control/path separator; không dùng khi lưu/đọc file. |
| created_at | TIMESTAMPTZ | Không | now() | Index cho cleanup | Lúc upload hoàn tất. |
| attached_at | TIMESTAMPTZ | Có | NULL | Cùng article_id khi attach | Lúc first attach; không đổi khi bài tạm về Draft. |

Owner FK dùng CASCADE metadata nếu tài khoản bị xóa vật lý bởi vận hành; việc xóa User ngoài API công khai v1.0. Article FK dùng ON DELETE SET NULL khi purge vật lý; cleanup không phục vụ ảnh sau purge cho public. Thao tác xóa Article bình thường chỉ đặt deleted_at, giữ metadata/file cho retention và backup.

Service phải kiểm media.owner_id=article.author_id, và article_id NULL hoặc trùng bài đang sửa; FK không tự thực thi điều kiện cùng owner. Khi attach, kiểm/xuất metadata dưới khóa row trong cùng transaction Article. Loại URL local giả, path traversal và ảnh thuộc bài khác; kiểm cả cover_image_url lẫn URL ảnh local trong Markdown.

### 4.3. Khóa, index và quy tắc toàn vẹn

| Nhóm | Ràng buộc và tầng thực thi |
|---|---|
| User/Auth | Unique username; normalize email trim/lower tại service và unique index LOWER(email); role USER/ADMIN do CHECK; kiểm email trùng sau normalize trước migration. |
| Article | CHECK status DRAFT/PUBLISHED; view_count>=0; unique slug. Index public (status,is_hidden,deleted_at,published_at DESC,id DESC), index author_id. Ownership, published content và max 5 tag tại service. |
| Tag | Unique normalized_name/slug; service trim/lower và validate màu. Database unique quyết định khi hai request tạo đồng thời. |
| Series | PK cặp series/article; UNIQUE(series_id,position), CHECK position>0. Khóa Series, xóa/tái tạo tập liên kết trong transaction khi reorder để tránh collision tạm. |
| Comment | FK parent tự tham chiếu; service kiểm cùng article, parent gốc/chưa xóa, max 2.000 ký tự; parent delete/reply dùng cùng row lock protocol. |
| Vote/Bookmark | Unique (user_id,article_id). Vote CHECK IN(-1,+1); trạng thái hủy xóa row. Transaction/upsert chống duplicate, rollback khi lỗi. |
| Media | UUID/storage_key unique; FK owner/article; CHECK MIME/size/dimensions/hash. Service kiểm ownership/binding/read visibility và file trong upload root. |

Mười ba FK core đều khai báo CASCADE khi xóa vật lý: articles.author_id, series.author_id; comments.article_id/user_id/parent_id; votes.article_id/user_id; bookmarks.article_id/user_id; article_tags.article_id/tag_id; series_articles.series_id/article_id. **Logical delete không kích hoạt cascade**. Xóa Tag hoặc Series vật lý chỉ xóa bảng nối tương ứng; Article vẫn còn.

### 4.4. Vòng đời và transaction

```mermaid
---
config:
  layout: grid
  layered:
    edgeRouting: straight
    lineHops: gap
  sequence:
    rightAngles: true
  look: classic
  grid:
    curve: linear
    lineHops: gap
    rowGap: 100
    columnGap: 180
    placements:
      root_start: { row: 1, column: 1 }
      Draft: { row: 2, column: 1 }
      Published: { row: 2, column: 2 }
      DraftHidden: { row: 3, column: 1 }
      Hidden: { row: 3, column: 2 }
      Deleted: { row: 4, column: 2 }
      root_end: { row: 5, column: 2 }
  flowchart:
    curve: linear
---
stateDiagram-v2
    direction TB
    [*] --> Draft : create [User]
    Draft --> Published : publish [Owner, valid]
    Published --> Draft : unpublish [Owner]
    Published --> Hidden : hide [Admin]
    Hidden --> Published : unhide [Admin]
    Hidden --> DraftHidden : unpublish [Owner]
    DraftHidden --> Hidden : publish [Owner, valid]
    Draft --> Deleted : delete [Owner]
    DraftHidden --> Deleted : delete [Owner]
    Published --> Deleted : delete [Owner or Admin]
    Hidden --> Deleted : delete [Owner or Admin]
    Deleted --> [*]
```

**Hình 4.2.** Trạng thái nhìn từ nghiệp vụ. Vật lý status chỉ DRAFT/PUBLISHED; Hidden biểu diễn status=PUBLISHED và is_hidden=true, Deleted biểu diễn deleted_at khác NULL. Draft = DRAFT/false; Published = PUBLISHED/false; Hidden = PUBLISHED/true; DraftHidden = DRAFT/true. Owner đưa bài hidden về DraftHidden vẫn giữ is_hidden=true; publish lại không tự gỡ kiểm duyệt. Chỉ Admin được unhide khi bài thuộc phạm vi Published.

Article+Tag+first media binding ghi trong một transaction. Trước commit kiểm đủ tag/media tồn tại và đúng quyền; bất kỳ lỗi nào rollback toàn bộ. Series giữ link/position của bài Draft/Hidden nhưng public query bỏ bài đó và đếm cùng predicate. published_at giữ lần xuất bản đầu, slug không đổi khi sửa title.

Upload kiểm stream ngay khi vượt 5.242.880 byte, extension/MIME/decode phải khớp PNG/JPEG/WebP, kích thước <=25 triệu pixel. File tạm và metadata được ghi theo quy trình có bù trừ; chỉ trả 201 khi metadata commit và file hoàn tất. Lỗi giữa chừng xóa file tạm; job định kỳ đối chiếu metadata/file để dọn orphan sau crash. Ảnh chưa attach quá 24 giờ được cleanup dưới khóa, kiểm lại chưa attach trước xóa; không xóa ảnh đã attach chỉ vì tạm unpublish.

GET ảnh đi qua service, không mount volume thành public static. Ảnh chưa attach chỉ owner; ảnh Draft chỉ owner; Published hidden owner/Admin; Published public mọi người; Article đã deleted luôn 404. Response file dùng MIME đã kiểm, nosniff và Cache-Control: private,no-store để lần đọc mới luôn kiểm trạng thái. Không cam kết thu hồi bản sao đã tải về trước khi bài bị ẩn.

### 4.5. Kế hoạch migration và ví dụ dữ liệu

Alembic tạo core schema nếu DB chưa có; đối với DB cũ, kiểm email normalized trùng trước unique LOWER(email), kiểm position/view_count không hợp lệ trước CHECK, tạo media_assets và index bằng revision riêng. Backfill có kiểm soát, không tự xóa dữ liệu trùng. Mỗi revision có downgrade; backup PostgreSQL/uploads trước triển khai và thực hành restore trên DB riêng. Không sửa schema thủ công ngoài migration.

```json
{
  "article": {"id":42,"author_id":8,"slug":"hoc-fastapi","status":"PUBLISHED","is_hidden":false,"deleted_at":null},
  "article_tags": [{"article_id":42,"tag_id":1},{"article_id":42,"tag_id":2}],
  "series_articles": [{"series_id":7,"article_id":42,"position":1}],
  "vote": {"user_id":9,"article_id":42,"value":1},
  "media": {"id":"3d1dbfd8-e870-4bd0-b1f3-2e75f4771188","owner_id":8,"article_id":42,"mime_type":"image/png"}
}
```

Ví dụ chỉ minh họa quan hệ, lược bỏ các trường còn lại cho dễ đọc. Với ảnh trên, quyền đọc phụ thuộc Article 42; nếu Article chuyển Draft, user 9 và Admin không phải owner không được đọc ảnh hoặc nội dung Draft.

## 5. Thiết kế giao diện người dùng

### 5.1. Screen map và quyền

```mermaid
---
config:
  layout: layered
  layered:
    edgeRouting: straight
    lineHops: gap
  sequence:
    rightAngles: true
  look: classic
  flowchart:
    curve: linear
---
flowchart TB
    H["Trang chu / tim kiem"] --> A["Chi tiet bai + tuong tac"]
    H --> L["Dang nhap / dang ky"]
    L --> M["Ho so ca nhan /me"]
    M --> B["Bookmark cua toi"]
    M --> D["Dashboard bai viet"]
    D --> E["Editor Markdown + preview"]
    E --> A
    D --> S["Quan ly Series + reorder"]
    S --> P["Series cong khai / navigation"]
    P --> A
    M -->|"role ADMIN"| K["Kiem duyet Published / Hidden"]
    K --> T["Quan ly Tag"]
    K -->|"doc voi JWT Admin"| A
    A -->|"Guest tuong tac"| L
```

**Hình 5.1.** Điều hướng chính. Tác giả là role hành vi của thành viên, không cần đăng ký role riêng. Vùng thông tin tác giả công khai nằm trong bài bằng AuthorSummary; v1.0 không có trang hồ sơ công khai độc lập hay API author-filter chưa đặc tả.

| ID | Màn hình/route frontend | Dữ liệu/API và hành vi |
|---|---|---|
| UI-01 | Trang chủ `/` | Feed public, Tag, Series công khai; CTA tìm/viết bài. |
| UI-02 | `/search`, `/tags/[slug]` | q+tag AND, bộ lọc trên URL, đổi filter về page=1. |
| UI-03 | `/articles/[slug]` | Đọc an toàn, vote/bookmark/comment, Series navigation; owner Draft preview và Admin hidden preview có JWT. |
| UI-04/05 | `/login`, `/register` | Form có label, lỗi inline; không có field role. next chỉ chấp nhận đường dẫn nội bộ, chặn //, backslash hoặc URL scheme. |
| UI-06 | Khối tác giả trong bài | AuthorSummary id/username/full_name/avatar; không email/role/Draft hoặc route hồ sơ public riêng. |
| UI-07 | `/me` | Xem/sửa profile của chính mình; GET/PATCH users/me. |
| UI-08 | `/me/bookmarks` | Danh sách cá nhân; article=null hiện “Bài viết không còn khả dụng” và cho bỏ lưu. |
| UI-09 | `/dashboard/articles` | Bài của owner, lọc Draft/Published; preview, edit, đưa về Draft và xác nhận xóa mềm. |
| UI-10 | `/editor/new`, `/editor/[id]` | ByteMD/GFM/code highlighting; tối đa 5 Tag, upload/progress, Draft/Publish và cảnh báo rời trang chưa lưu. |
| UI-11/12 | `/dashboard/series`, `/dashboard/series/[id]` | CRUD/reorder bằng kéo thả và nút lên/xuống; giữ dòng Draft/Hidden đã có, chỉ thêm mới bài public cùng owner. |
| UI-13 | `/series/[slug]` | Chỉ bài public theo position; nút trước/sau disabled ở hai đầu. |
| UI-14 | `/admin/articles` | List Published/Hidden, xem nội dung, hide/unhide/delete; reason, revision conflict và audit. |
| UI-15 | `/admin/tags` | Tạo/sửa màu/description, normalize tên; xóa hai pha với count đúng phạm vi kiểm duyệt. |
| UI-16 | Trạng thái hệ thống | 401/403/404/500/offline, request_id và retry phù hợp; không tiết lộ resource private. |

### 5.2. Các luồng chính

1. **Đọc/tìm:** nhập q, chọn Tag, mở bài; Back giữ filter và page. Không kết quả hiện Empty; trang vượt phạm vi cho nút về trang 1, không tự tạo dữ liệu.
2. **Viết/xuất bản:** đăng nhập → editor → upload hợp lệ → preview → lưu Draft hoặc Publish. Published yêu cầu title/content sau trim khác rỗng; Draft cho phép đang dở. PUT gửi đầy đủ title/content/status/summary/cover/tag_ids để không vô tình mất dữ liệu.
3. **Tương tác:** Guest được chuyển login với next an toàn; sau login trở lại bài. Vote bấm lại gửi 0, bookmark gửi saved; comment max2.000 ký tự, chỉ reply gốc.
4. **Series:** chọn bài public của mình → reorder → lưu toàn bộ article_ids trong transaction. Dòng Draft/Hidden đã thuộc Series vẫn hiện riêng owner; không lọc chúng ra khỏi payload và làm mất membership.
5. **Kiểm duyệt:** Admin mở hidden Published bằng token để đọc; hide/unhide/delete là các dialog riêng. Delete là soft delete, không có nút restore v1.0; owner không tự bỏ hidden bằng sửa bài.

Mở lại editor bằng ID: GET /me/articles?id=42&page=1 trả slug, sau đó GET /articles/{slug} với JWT owner. Series tương tự GET /series?scope=mine&id=7&page=1 rồi GET /series/{slug}. Lookup rỗng hoặc detail 404 được xử lý như tài nguyên không khả dụng; không quét mọi trang hay giả định một GET detail theo ID chưa tồn tại.

### 5.3. Trạng thái, responsive và accessibility

| Nhóm màn hình | Loading/Empty | Error và bảo toàn thao tác |
|---|---|---|
| Feed/search/detail | Skeleton; search rỗng có xóa bộ lọc | 404 chung cho tài nguyên không được phép; 500 có request_id và retry. |
| Auth/profile | Spinner giữ kích thước nút, khóa gửi lặp | 401 chung, 409 trùng email, 422 gần field; giữ input hợp lệ, không hiện password vào log. |
| Dashboard/editor | Skeleton form, upload progress, trạng thái đang lưu | 401/offline giữ nội dung hiện tại; Publish thiếu dữ liệu focus field lỗi; rời trang chưa lưu có dialog. |
| Series | Skeleton, Empty hướng dẫn xuất bản/tạo chuỗi | 403/422 giữ thứ tự người dùng đang sửa; đánh dấu bài tạm không public. |
| Admin/Tag | Table skeleton, Empty đúng bộ lọc | 409 revision/usage đổi: tải lại và xác nhận lại; không tự retry hành động phá hủy. |

Desktop 1440px dùng container tối đa1280px và lưới12 cột; tablet768px lưới8 cột; mobile375px một cột, menu Drawer, bảng chuyển card hoặc scroll trong vùng riêng. Không để body tràn ngang; code block được cuộn ngang. Editor desktop chia soạn/preview, mobile dùng hai tab. Series reorder có nút lên/xuống thay thế kéo thả.

Nhãn form cố định, lỗi gắn aria-describedby/aria-invalid; focus thấy rõ, thứ tự Tab theo nội dung, nút icon có aria-label. Dialog giữ focus, Esc đóng khi không đang commit và trả focus về trigger. Mục tiêu tương phản chữ thường>=4.5:1 và vùng chạm44x44px; trạng thái có text/icon, không chỉ màu; tôn trọng prefers-reduced-motion. Màn hình chính kiểm ở hai phiên bản gần nhất Chrome/Firefox/Edge khi triển khai.

### 5.4. Minh họa prototype

Các hình sau là mockup từ prototype thiết kế của nhóm cho Auth, Editor, Series và Admin, có bản mobile375px. Chúng minh họa bố cục và trạng thái; các con số/tài khoản là dữ liệu ví dụ, không phải kết quả backend. Bản thiết kế API và quy tắc ở Mục 4/6 là nguồn chuẩn nếu caption hoặc số liệu mẫu trong prototype rút gọn.

<!-- UI_FIGURES -->

### 5.5. Quy tắc render và ảnh trong editor

Markdown gốc được lưu để tiếp tục chỉnh sửa. Backend render rồi sanitize HTML bằng allowlist; frontend preview dùng cùng policy, giữ code block/GFM nhưng loại script/iframe/event handler và unsafe URL. Comment/metadata dùng text encoding. Server không tự tải URL ảnh external từ input để tránh truy cập tài nguyên mạng tùy ý; remote HTTP(S) là tài nguyên ngoài quyền kiểm soát của DevConnect.

Ảnh local tham chiếu bằng `/api/v1/media/{uuid}`. Với Draft/private, frontend authenticated-fetch bytes bằng Authorization rồi tạo blob URL cho phiên preview, thu hồi blob khi thay đổi/đóng; không lưu blob URL vào Markdown. Không đưa JWT vào URL hoặc shared cache. Khi xuất bản, Guest đọc qua cùng route và service kiểm Article public ở mỗi request. Đăng xuất/đổi tài khoản xóa dữ liệu private khỏi state/cache giao diện.

## 6. Thiết kế xử lý và giao tiếp API

### 6.1. Quy ước và schema

Base `/api/v1`, JSON UTF-8; upload dùng multipart. List page>=1 mặc định1, page_size1..50 mặc định10; trang vượt phạm vi trả data=[] với tổng thật. ID dương, enum/length/type được kiểm ở schema, không nhận bool thay integer. Extra JSON/server-only field trả422. Guest thiếu token ở route bảo vệ nhận401; đã đăng nhập sai quyền nhận403; private detail không thấy resource nhận404 chung.

```json
{"success":true,"message":"Thành công","data":{"id":42}}
```

```json
{"success":true,"data":[],"meta":{"page":1,"page_size":10,"total_items":0,"total_pages":0}}
```

```json
{"success":false,"error":{"code":"ARTICLE_NOT_FOUND","message":"Không tìm thấy bài viết.","details":null}}
```

Response có dữ liệu owner/Admin dùng Cache-Control: private,no-store; không chia sẻ response có JWT với Guest/user khác qua CDN/SSR/application cache. GET media thành công trả bytes ảnh với Content-Type đã kiểm và nosniff; đây là ngoại lệ có chủ đích đối với JSON envelope, lỗi vẫn dùng error contract.

| Schema request | Trường và validation |
|---|---|
| Register | email<=255, username<=64, password8..128, full_name<=120/null; server role=USER. |
| Login/ProfilePatch | Login email+password; profile chỉ full_name/bio/avatar_url theo giới hạn DB; cấm role/is_active/password_hash/id. |
| ArticleWrite | title0..255, content_markdown0..100.000, summary<=500/null, cover_image_url<=500/null, status DRAFT/PUBLISHED, tag_ids0..5 positive unique. Published cần title/content sau trim; PUT đầy đủ. |
| SeriesWrite | title1..255, description<=10.000/null, article_ids<=200 positive unique theo thứ tự; PUT toàn bộ membership. |
| TagWrite | name trim1..64, normalized_name do server lower, description<=255/null, color_hex #RRGGBB; slug server cấp/giữ ổn định. |
| ModerationWrite | action hide/unhide/delete, reason trim1..500, expected_updated_at RFC3339 bắt buộc, confirm_delete=true cho delete. |
| Comment/Vote/Bookmark | content trim1..2.000, parent_id/null; value=-1/0/+1; saved:boolean. Danh tính lấy từ JWT. |
| Upload | Một file PNG/JPEG/WebP, byte1..5.242.880, decode thật và tối đa25 triệu pixel; không nhận owner/article giả trong body. |

Response public ArticleSummary chỉ có id/title/slug/summary/cover, AuthorSummary, tags, status/is_hidden của bài hợp lệ, view_count/vote_score và timestamps. Detail thêm content_markdown/content_html đã sanitize và viewer_state theo context người xem. Guest nhận viewer_state=null; User đã xác thực nhận {user_vote:-1|0|1,saved:boolean} của chính mình, kể cả khi đọc bài public. Không suy user_vote từ vote_score; lookup hai trạng thái theo cặp current_user/article, không nhận user_id từ client. Bản Detail có context người dùng luôn private,no-store; Guest không được dùng chung cache với bản có JWT. AuthorSummary không có email/password/role. Owner Series detail thêm article_ids và memberships có state/position/ArticleSummary của chính owner; soft-deleted member có article=null. Public Series chỉ có articles/navigation hợp lệ và count cùng scope.

Ví dụ phần trạng thái cá nhân khi đọc lại bài sau reload (các field Detail khác lược bỏ):

```json
{"viewer_state":{"user_vote":1,"saved":true}}
```

Guest nhận `viewer_state=null`; User chưa vote/chưa lưu nhận `{"user_vote":0,"saved":false}`. UI hydrate nút active từ Detail trước khi cho tương tác; bấm lại Upvote đã chọn gửi0. Khi đổi tài khoản/đăng xuất, bỏ state/cache cũ rồi tải Detail theo identity mới; không giữ lựa chọn của người trước. Kiểm chứng User A vote+1/lưu bài → reload vẫn active → bấm lại hủy; User B và Guest không nhận lựa chọn của A.

### 6.2. Danh mục endpoint

| ID | Method / endpoint | Quyền | Thành công và xử lý chính |
|---|---|---|---|
| H01 | GET /health | Public | 200 API/DB ready; 503 DB lỗi, không lộ connection string. |
| AU01 | POST /auth/register | Guest | 201 User an toàn; 409 email/username trùng; role do server. |
| AU02 | POST /auth/login | Guest | 200 access_token/token_type/user; 401 chung khi sai hoặc inactive. |
| AU03 | GET /users/me | User | 200 hồ sơ của mình, không password_hash. |
| AU04 | PATCH /users/me | User | 200 field cho phép; 422 extra/invalid. |
| A01 | GET /articles | Public | q substring title không phân biệt hoa/thường, escape %,_,backslash; tag slug; AND; public pagination/sort published_at DESC,id DESC. |
| A02 | GET /articles/{slug} | Public/Owner/Admin | Detail có viewer_state theo optional JWT; Public đọc bài public; owner đọc Draft/hidden của mình; Admin đọc hidden Published, không Draft người khác; deleted luôn404. |
| A03 | POST /articles | User | 201 ArticleWriteResult; transaction Article+Tag+media binding; slug server sinh/fallback/suffix chống trùng. |
| A04 | PUT /articles/{id} | Owner | 200 thay nhóm field đầy đủ, không đổi author/slug/is_hidden; 403 khác owner kể cả Admin. |
| A05 | DELETE /articles/{id}?confirm=true | Owner | 200 id/deleted_at, soft delete; thiếu confirm422; lặp sau xóa404. |
| A06 | GET /me/articles | User | Pagination bài owner, status/id optional; gồm hidden, không soft-deleted; lookup id khác owner trả200 rỗng. |
| U01 | POST /uploads/images | User | 201 id/url/mime_type/size_bytes/width/height; orphan private tới first attach; 413/415/422 theo lỗi. |
| U02 | GET /media/{uuid} | Optional User | Bytes ảnh sau kiểm quyền theo Article/owner; 404 chung khi không được đọc; không static bypass. |
| S01 | GET /series | Public/User | scope=public/mine, id optional; public chỉ có chuỗi có bài public, mine gồm rỗng của owner; 401 mine thiếu token. |
| S02 | GET /series/{slug} | Public/Owner | Public detail/navigation; owner thêm memberships đầy đủ; không có bài public và không owner404. |
| S03 | POST /series | User | 201 owner detail; thêm mới chỉ bài public cùng owner; transaction/rollback. |
| S04 | PUT /series/{id} | Owner | 200 thay đầy đủ membership/reorder; giữ Draft/hidden đã có, không thêm mới; 403/404/422 phù hợp. |
| S05 | DELETE /series/{id}?confirm=true | Owner | 200 id; xóa Series/link, giữ Article. |
| G01 | GET /tags | Public | Pagination Tag metadata, sort normalized_name/id; không usage_count hoặc article private count. |
| C01 | GET /articles/{id}/comments | Public | Trang comment gốc/reply theo parent_id, thứ tự created_at/id; 404 bài không public; tối đa50. |
| C02 | POST /articles/{id}/comments | User | 201 comment; 400 reply cấp3/cha đã xóa; 404 cha khác bài/bài không public; 422 content sai. |
| C03 | DELETE /comments/{id} | Owner comment/Admin | 200 id/is_deleted; logical delete giữ reply; chủ bài không tự có quyền xóa comment người khác. |
| V01 | POST /articles/{id}/vote | User | 200 user_vote/vote_score; set trạng thái đích, 0 xóa; unique và transaction. |
| B01 | GET /me/bookmarks | User | List cá nhân; bài không public trả article=null, không title/slug/author. |
| B02 | POST /articles/{id}/bookmark | User | 200 article_id/saved; saved=false xóa quan hệ của mình kể cả bài mất public; không lộ metadata. |
| M01 | GET /admin/articles | Admin | Pagination Published chưa xóa, visible/hidden optional; không Draft/count Draft. |
| M02 | PATCH /admin/articles/{id}/moderation | Admin | 200 trạng thái; revision check+write nguyên tử; 409 ARTICLE_STATE_CHANGED, 422 thiếu confirm/reason. |
| M03 | POST /admin/tags | Admin | 201 Tag; 409 TAG_NAME_EXISTS hoặc slug conflict, rollback khi unique race. |
| M04 | PUT /admin/tags/{id} | Admin | 200 Tag, slug ổn định; 404 thiếu, 409 trùng normalized_name. |
| M05 | DELETE /admin/tags/{id} | Admin | Hai pha confirm/expected_usage; cảnh báo/count chỉ Published chưa xóa gồm hidden; xóa mọi link nhưng không trả tổng link Draft. |

Danh mục có **30 operation thiết kế**. So với inventory scaffold, U02 là route đọc ảnh được bổ sung để thực thi quyền ảnh Draft. Nó đi kèm media_assets ở Mục 4; không mô tả như endpoint đã tồn tại trong backend. Đăng xuất v1.0 xóa access token và private state phía client; không có server revoke/refresh endpoint nâng cao.

M05 chưa confirm trả409 TAG_DELETE_CONFIRMATION_REQUIRED với tag_id/usage_count trong phạm vi kiểm duyệt. UI phải ghi rõ phạm vi đó, không gọi là tổng mọi liên kết. Sau xác nhận gửi confirm=true&expected_usage=N; usage đổi trả409 TAG_USAGE_CHANGED và cần xác nhận lại; thành công chỉ trả id. Đường gắn Tag và xóa Tag phối hợp row lock để không có insert liên kết xen giữa check/delete.

POST tạo tài nguyên chưa có idempotency key: mất phản hồi không tự retry mù; UI kiểm lại danh sách quản lý hoặc yêu cầu người dùng xác nhận. PUT vẫn có thể đổi updated_at; Article/Series v1.0 dùng last completed write và không cam kết merge sửa đồng thời nhiều tab. M02 có revision guard: 409 phải tải lại và xác nhận hành động trên bản mới; không tự retry timestamp mới.

### 6.3. Sequence: đăng nhập

```mermaid
---
config:
  layout: layered
  layered:
    edgeRouting: straight
    lineHops: gap
  sequence:
    rightAngles: true
  look: classic
  flowchart:
    curve: linear
---
sequenceDiagram
    actor U as Thanh vien
    participant UI as Frontend
    participant A as AuthRouter
    participant S as AuthService
    participant DB as PostgreSQL
    U->>UI: Nhap email va password
    UI->>A: POST login
    A->>S: Payload da validate
    S->>DB: SELECT normalized email
    DB-->>S: User hoac khong co
    alt Sai password hoac inactive
        S-->>A: InvalidCredentials
        A-->>UI: 401 thong bao chung
    else Hop le
        S->>S: Verify Argon2, ky JWT co han
        S-->>A: Token va User an toan
        A-->>UI: 200 success envelope
        UI-->>U: Ve next noi bo hop le
    end
```

### 6.4. Sequence: upload, lưu bài và bảo vệ ảnh Draft

```mermaid
---
config:
  layout: layered
  layered:
    edgeRouting: straight
    lineHops: gap
  sequence:
    rightAngles: true
  look: classic
  flowchart:
    curve: linear
---
sequenceDiagram
    actor O as Owner
    participant UI as Editor
    participant M as MediaService
    participant S as ArticleService
    participant DB as PostgreSQL
    participant FS as Upload volume
    O->>UI: Chon anh va soan Markdown
    UI->>M: POST uploads, JWT
    M->>M: Kiem stream/MIME/decode/pixel
    M->>FS: Luu file an toan
    M->>DB: INSERT media owner, article=NULL
    M-->>UI: 201 id va controlled URL
    UI->>S: POST article Draft, tag_ids, URL media
    S->>DB: BEGIN va lock media, validate owner/tag
    alt Du lieu hoac ownership sai
        S->>DB: ROLLBACK
        S-->>UI: 403/422, khong luu do Article
    else Hop le
        S->>DB: INSERT Article va links, bind media
        S->>DB: COMMIT
        S-->>UI: 201 ArticleWriteResult
    end
    UI->>M: GET media, JWT owner
    M->>DB: Kiem owner va Article visibility
    M->>FS: Doc bytes neu duoc phep
    M-->>UI: Image bytes, no-store
    UI-->>O: Preview qua blob URL tam
```

### 6.5. Sequence: bình luận và trạng thái tương tác

```mermaid
---
config:
  layout: layered
  layered:
    edgeRouting: straight
    lineHops: gap
  sequence:
    rightAngles: true
  look: classic
  flowchart:
    curve: linear
---
sequenceDiagram
    actor U as User
    participant API as InteractionRouter
    participant S as InteractionService
    participant DB as PostgreSQL
    U->>API: POST comment (JWT, content, parent_id)
    API->>S: Payload va current_user
    S->>DB: BEGIN va kiem Article public, lock parent neu co
    alt Parent khac bai hoac bai khong public
        S->>DB: ROLLBACK
        S-->>API: 404 Resource not found
    else Parent la reply hoac da xoa
        S->>DB: ROLLBACK
        S-->>API: 400 Business rule violation
    else Hop le
        S->>DB: INSERT comment, COMMIT
        S-->>API: Comment moi
        API-->>U: 201 va thread dung cap
    end
    U->>API: POST vote value=1 hoac bookmark saved=true
    API->>S: Dat trang thai dich
    S->>DB: Upsert theo unique cap, tinh score neu vote, COMMIT
    API-->>U: 200 trang thai server
```

Khi xóa comment, service kiểm tác giả comment hoặc Admin, cập nhật is_deleted trong transaction và giữ reply. Khi đọc lại trả nhãn “Bình luận đã bị xóa”, author=null; reply vào comment đó bị chặn. Các thao tác trên bài không public bị từ chối theo BR-07; thao tác bỏ bookmark chỉ xóa quan hệ cá nhân, không cần công bố metadata bài.

### 6.6. Sequence: moderation có kiểm revision

```mermaid
---
config:
  layout: layered
  layered:
    edgeRouting: straight
    lineHops: gap
  sequence:
    rightAngles: true
  look: classic
  flowchart:
    curve: linear
---
sequenceDiagram
    actor A as Admin
    participant UI as Admin Panel
    participant S as AdminService
    participant DB as PostgreSQL
    A->>UI: Doc Published/Hidden va chon hide/delete
    UI->>S: PATCH action, reason, expected_updated_at, JWT
    S->>DB: BEGIN va lock Article Published chua xoa
    alt Khong co hoac Draft
        S->>DB: ROLLBACK
        S-->>UI: 404 chung
    else Revision thay doi
        S->>DB: ROLLBACK
        S-->>UI: 409 ARTICLE_STATE_CHANGED
        UI-->>A: Tai lai va xac nhan hanh dong moi
    else Du quyen va revision dung
        S->>DB: UPDATE is_hidden hoac deleted_at, COMMIT
        S->>S: Audit actor/object/action/result/request_id
        S-->>UI: 200 trang thai moi
    end
```

Service kiểm role trước lookup tài nguyên và vẫn kiểm Article ở mỗi mutation; UI không được đổi expected_updated_at tự động để vượt xung đột. Audit không ghi token/Markdown. Response thành công chỉ trả sau commit; nếu DB rollback thì không ghi audit như một mutation thành công.

## 7. Truy vết và tiêu chí kiểm chứng thiết kế

### 7.1. User Story và thiết kế đáp ứng

| US | Chức năng | Dữ liệu / API | UI và tiêu chí kiểm chứng |
|---|---|---|---|
| US-01 | Đọc bài công khai | Article/Tag; A01/A02 | UI-01/03; chỉ public, render an toàn/code highlighting. |
| US-02 | Search + Tag | ArticleTag; A01/G01 | UI-02; q+tag AND, count và pagination nhất quán. |
| US-03 | Bookmark | Bookmark; B01/B02 | UI-03/08; một cặp, saved idempotent, không metadata private. |
| US-04 | Vote | Vote; V01 | UI-03; +1/-1/0, retry cùng giá trị không đổi ý nghĩa, score tổng đúng. |
| US-05 | Comment hai cấp | Comment; C01–C03 | UI-03; đúng owner/Admin delete, cha cùng bài, giữ reply và chặn cấp3. |
| US-06 | Markdown/upload | Article/MediaAsset; A03/A04/U01/U02 | UI-10; MIME/decode/size, preview và ảnh Draft có kiểm quyền. |
| US-07 | Article lifecycle | Article/ArticleTag; A03–A06 | UI-09/10; Draft/publish/soft delete, max5 Tag, không mass assignment. |
| US-08 | Series | Series/SeriesArticle; S01–S05 | UI-11/12/13; cùng owner, reorder nguyên tử, public navigation không rò Draft. |
| US-09 | Moderation | Article; M01/M02 | UI-14; Published/Hidden, reason/revision/audit; không đọc Draft người khác. |
| US-10 | Tag admin | Tag/ArticleTag; M03–M05/G01 | UI-15; trim/lower unique và cảnh báo xóa đúng scope, giữ Article. |
| US-11 | Auth/profile/role | User; AU01–AU04 | UI-04/05/07; Argon2/JWT/active và cấm tự cấp Admin. |

### 7.2. Yêu cầu phi chức năng

| NFR | Mục tiêu yêu cầu | Quyết định thiết kế và cách kiểm chứng khi cài đặt |
|---|---|---|
| NFR-01 | >=95% request <=2s với >=1.000 bài, 20 user đồng thời | Index public, query/count không duplicate join, pagination; đo trên cấu hình demo cố định, loại ảnh/Internet ngoài phép đo. |
| NFR-02 | Default10, max50, không list vô hạn | Query DTO chung; comment roots/replies phân trang riêng; thử trang vượt và page_size51. |
| NFR-03 | Password hash/salt, không plaintext | Argon2, không response/log hash/password; kiểm dữ liệu lưu và output API. |
| NFR-04 | JWT/role/ownership ở backend | Ma trận Guest/A/B/Admin, token hết hạn/inactive; private data và ảnh đều cần auth policy. |
| NFR-05 | Sanitize và upload an toàn | Output allowlist, preview cùng policy, MIME+decode+byte/pixel cap; thử XSS/unsafe URL/ảnh giả/hỏng/quá giới hạn. |
| NFR-06 | Toàn vẹn và rollback | FK/unique/CHECK, transaction/row lock/upsert; kiểm lỗi giữa chừng, concurrency và DB PostgreSQL thật. |
| NFR-07 | Compose và health phản ánh 3 tầng | DB SELECT1 timeout/503, health frontend, durable volumes; khởi động lại và gây DB lỗi trong môi trường kiểm thử. |
| NFR-08 | 375/768/1440 và browser tương thích | Responsive UI, table/code scroll vùng riêng; test hai phiên bản gần nhất Chrome/Firefox/Edge. |
| NFR-09 | Label/focus/keyboard/lỗi không mất dữ liệu | Dialog focus trap, nút reorder bàn phím, aria field errors, form giữ nội dung; keyboard walkthrough. |
| NFR-10 | Dễ bảo trì/kiểm thử | Router/Schema/Service/Model, Alembic, lint/review; tối thiểu30 case theo SRS, kế hoạch kiểm thử nhóm hướng40 case/10 sâu. |
| NFR-11 | Request ID/log/audit, không secret | Middleware log method/path/status/duration, audit moderation và kết quả; kiểm trace request và redact secrets. |
| NFR-12 | Backup/restore PostgreSQL và uploads | Backup đồng bộ trước deploy, restore thử DB/file volume và kiểm bài/ảnh đọc đúng quyền sau khôi phục. |

Các tiêu chí trên là kế hoạch kiểm chứng từ thiết kế; không phải kết quả Passed hoặc số đo đã thực hiện. Giai đoạn cài đặt cần migration cho schema đích, endpoint/service/tests, UI gọi API và evidence runtime riêng.

### 7.3. Các quyết định thống nhất trong bản thiết kế

| Chủ đề | Quyết định phiên bản 1.0 |
|---|---|
| Draft/Admin | Owner-only Draft; Admin đọc Published/Hidden để kiểm duyệt, không sửa nội dung owner. |
| Vote/Bookmark/Comment | Trạng thái đích idempotent; value0/savedfalse hủy; logical delete comment, Admin được xóa, max2.000 ký tự. |
| Ảnh Draft | Media metadata và controlled read route; một ảnh local gắn tối đa một Article; orphan private/24h cleanup; không public static. |
| Editor/Series | PUT đầy đủ, lookup id trong list quản lý; owner memberships giữ Draft/Hidden; public chỉ articles/navigation hợp lệ. |
| Tag count/delete | Count Published chưa xóa gồm hidden trong scope Admin; không đếm Draft; xác nhận hai pha, xóa mọi link nhưng giữ Article. |
| Hồ sơ công khai | AuthorSummary inline; không API/page public profile hoặc author-filter riêng trong v1.0. |
| Delete/retention | Article soft delete, không restore endpoint; Tag/Series vật lý chỉ cascade link; dữ liệu/backup không được mô tả là đã hard delete. |
| Giao diện/scope | White-first xanh dương; không follow/chat/notification/Admin users/refresh nâng cao; prototype minh họa, không thay kết quả hệ thống. |

### 7.4. Quy ước ký hiệu và bố cục sơ đồ

Mô hình quan niệm dùng association UML và bội số; lớp cài đặt dùng dependency khi một thành phần gọi/dùng thành phần khác. ERD dùng Crow’s Foot; bốn quan hệ tới ArticleTag/SeriesArticle là identifying vì FK thuộc PK ghép, mười một quan hệ khác là non-identifying. Lifeline/message trong sequence đi từ trên xuống theo thời gian: nét liền có đầu kín là gọi đồng bộ; nét đứt có đầu mở là trả kết quả. State transition ghi event [guard]; chỉ Admin có nhánh unhide. Sơ đồ kiến trúc/screen map là sơ đồ cấu trúc/điều hướng có nhãn, không gọi là UML activity hoặc DFD.

Đường nối được bố trí thẳng/vuông góc để dễ đọc, giảm giao cắt và không che nhãn. Đây là lựa chọn trình bày; ngữ nghĩa vẫn do loại nét/mũi tên/cardinality quyết định. Đường tự liên kết có các đoạn gấp vuông, không làm tròn thành đường cong. Hình tròn bội số, actor và góc bo của node không phải đường quan hệ. Cây phân rã dùng nhánh thẳng đơn sắc, không dùng mũi tên biểu diễn luồng thực thi.

## 8. Tài liệu tham chiếu

1. Mẫu giảng viên **Template#2-ThietKe-Compact-2019.docx**, tệp người dùng cung cấp; dùng cấu trúc Bảng đánh giá, Mô hình quan niệm, Kiến trúc, Dữ liệu và yêu cầu thiết kế UI trong phần giới thiệu.
2. DevConnect **Analysis Report**, §§3.2–4.3: 11 US/UC, 10 BR và 12 NFR.
3. DevConnect **ADR-0001**, **ARCHITECTURE** và **SYSTEM_DESIGN**: baseline nghiệp vụ, boundary, mô hình và hợp đồng ban đầu.
4. DevConnect **D04 ERD Reconciliation**, **D05 Content Data Dictionary**, **D10 Content Contract/Frontend Handoff**: dữ liệu và API nội dung.
5. DevConnect **Design Report** bản tổng hợp D02/D06/D09; **D08 UI Flow/Prototype** của nhóm, snapshot dc66176 ngày05/12/2026; dùng làm nguồn minh họa và đã chuẩn hóa các khác biệt trong Mục7.3.
6. Scaffold `backend/app/models` và `backend/app/db/base.py` tại develop553eff1: đối chiếu 9 bảng/62 cột/13 FK. Schema media/route đọc ảnh, functional email index và một số CHECK là thiết kế bổ sung được trình bày ở Mục4, chưa được coi là code đã triển khai.

7. [OMG — Unified Modeling Language 2.5.1](https://www.omg.org/spec/UML/2.5.1/): §§7.7 Dependency,11.5 Association,14 StateMachines,17 Interactions; chuẩn ngữ nghĩa UML.
8. [Mermaid — ER diagrams](https://mermaid.js.org/syntax/entityRelationshipDiagram.html), [Class diagrams](https://mermaid.js.org/syntax/classDiagram.html), [State diagrams](https://mermaid.js.org/syntax/stateDiagram.html), [Sequence diagrams](https://mermaid.js.org/syntax/sequenceDiagram.html): đối chiếu cú pháp và renderer, truy cập05/12/2026. Phiên bản build cụ thể ghi trong metadata kiểm tra.

Bản Markdown và HTML có cùng nội dung báo cáo. Hình/ảnh được nhúng vào bộ nộp; bản HTML mở độc lập không cần mạng hoặc tải thư viện Mermaid từ CDN.
