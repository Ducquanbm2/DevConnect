# D04 — Đối chiếu ERD với 9 bảng ORM

Owner: Trần Nhật Trường — 24120486. Reviewer: Nguyễn Đức Quân.
Ngày: 03/12/2026. Baseline: develop `6a61a9f`.
Trạng thái: bản nháp kỹ thuật sẵn review; D02/D03 chưa có minh chứng duyệt, chưa nghiệm thu D04. Không thay model/migration trong task này.

## Nguồn và ký hiệu

Nguồn: SYSTEM_DESIGN §1, ADR-0001, `backend/app/models/*.py`, `backend/app/db/base.py`. “Có trong ORM” chỉ chứng minh khai báo nguồn, không chứng minh DB triển khai đã có constraint; chưa có migration/DB để introspect.

`||` đúng một; `o{` không hoặc nhiều; `o|` không hoặc một. FK nullable chỉ áp dụng comments.parent_id. Hai bảng nối có PK ghép, mỗi dòng trỏ đúng một bản ghi mỗi phía. Hình sau mô tả khai báo ORM hiện tại; sai lệch với thiết kế đích được ghi riêng ở dưới.

```mermaid
erDiagram
    USERS ||--o{ ARTICLES : authors
    USERS ||--o{ SERIES : owns
    USERS ||--o{ COMMENTS : writes
    USERS ||--o{ VOTES : casts
    USERS ||--o{ BOOKMARKS : saves
    ARTICLES ||--o{ ARTICLE_TAGS : classified_by
    TAGS ||--o{ ARTICLE_TAGS : labels
    SERIES ||--o{ SERIES_ARTICLES : contains
    ARTICLES ||--o{ SERIES_ARTICLES : appears_in
    ARTICLES ||--o{ COMMENTS : receives
    COMMENTS o|--o{ COMMENTS : parent
    ARTICLES ||--o{ VOTES : receives
    ARTICLES ||--o{ BOOKMARKS : saved_in
    USERS {
        int id PK
        varchar255 email UK
        varchar64 username UK
        varchar255 password_hash
        varchar120 full_name "nullable"
        text bio "nullable"
        varchar500 avatar_url "nullable"
        varchar16 role
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }
    ARTICLES {
        int id PK
        int author_id FK
        varchar255 title
        varchar280 slug UK
        varchar500 summary "nullable"
        text content_markdown
        varchar500 cover_image_url "nullable"
        varchar16 status
        boolean is_hidden
        int view_count
        timestamptz published_at "nullable"
        timestamptz deleted_at "nullable"
        timestamptz created_at
        timestamptz updated_at
    }
    TAGS {
        int id PK
        varchar64 name
        varchar64 normalized_name UK
        varchar80 slug UK
        varchar255 description "nullable"
        varchar16 color_hex
        timestamptz created_at
    }
    ARTICLE_TAGS {
        int article_id PK,FK
        int tag_id PK,FK
    }
    SERIES {
        int id PK
        int author_id FK
        varchar255 title
        varchar280 slug UK
        text description "nullable"
        timestamptz created_at
        timestamptz updated_at
    }
    SERIES_ARTICLES {
        int series_id PK,FK
        int article_id PK,FK
        int position
    }
    COMMENTS {
        int id PK
        int article_id FK
        int user_id FK
        int parent_id FK "nullable"
        text content
        boolean is_deleted
        timestamptz created_at
        timestamptz updated_at
    }
    VOTES {
        int id PK
        int user_id FK
        int article_id FK
        smallint value
        timestamptz created_at
        timestamptz updated_at
    }
    BOOKMARKS {
        int id PK
        int user_id FK
        int article_id FK
        timestamptz created_at
    }
```

## Khóa chính và cardinality

| Bảng | File model | PK | Khóa duy nhất khác |
|---|---|---|---|
| users | user.py | id | email, username (ORM hiện tại) |
| articles | article.py | id | slug |
| tags | tag.py | id | normalized_name, slug |
| article_tags | tag.py | (article_id, tag_id) | Không |
| series | series.py | id | slug |
| series_articles | series.py | (series_id, article_id) | (series_id, position) |
| comments | comment.py | id | Không |
| votes | vote.py | id | (user_id, article_id) |
| bookmarks | bookmark.py | id | (user_id, article_id) |

Một Article có 0..n Tag qua ArticleTag; giới hạn nghiệp vụ 0..5 do service. Một Article có thể ở 0..n Series, schema hiện không giới hạn một Series/article. Một Comment có 0..1 parent và 0..n reply; FK tự tham chiếu chưa giới hạn độ sâu hay bảo đảm parent cùng article.

## Tất cả foreign key và hành vi xóa vật lý

| FK nguồn | Đích | NULL | ON DELETE trong ORM |
|---|---|---|---|
| articles.author_id | users.id | Không | CASCADE |
| series.author_id | users.id | Không | CASCADE |
| comments.user_id | users.id | Không | CASCADE |
| comments.article_id | articles.id | Không | CASCADE |
| comments.parent_id | comments.id | Có | CASCADE |
| votes.user_id | users.id | Không | CASCADE |
| votes.article_id | articles.id | Không | CASCADE |
| bookmarks.user_id | users.id | Không | CASCADE |
| bookmarks.article_id | articles.id | Không | CASCADE |
| article_tags.article_id | articles.id | Không | CASCADE |
| article_tags.tag_id | tags.id | Không | CASCADE |
| series_articles.series_id | series.id | Không | CASCADE |
| series_articles.article_id | articles.id | Không | CASCADE |

Không có endpoint xóa User trong baseline; cascade trên User ở đây là quan sát, không phải duyệt thêm chức năng xóa tài khoản. Chính sách retention phải được Tech Lead chốt nếu mở phạm vi này.

## Soft delete và trạng thái

- Article DELETE nghiệp vụ đặt deleted_at; không chạy DELETE SQL, không kích hoạt cascade. Comment/vote/bookmark/link còn lại không được làm lộ article bị xóa qua public API.
- Comment có is_deleted theo ADR; xóa mềm không cascade replies, cần hiển thị placeholder theo spec Nguyên.
- Tag xóa vật lý sau xác nhận: cascade ARTICLE_TAGS, không xóa Article.
- Series xóa vật lý: cascade SERIES_ARTICLES, không xóa Article.
- Article về Draft: giữ SERIES_ARTICLES và position, public query lọc bài không công khai.
- HIDDEN = is_hidden=true; status vẫn chỉ DRAFT/PUBLISHED. Admin không đọc Draft người khác.

## Sai lệch, ràng buộc và việc bàn giao

| ID | Đối chiếu | Hiện có / còn thiếu | Tầng thực thi và owner |
|---|---|---|---|
| ERD-01 | Users email unique không phân biệt hoa thường | ORM unique(email), chưa LOWER(email) | Quân/T03: normalize service + functional unique migration, kiểm dữ liệu cũ |
| ERD-02 | Users role và Article status | Có CHECK role USER/ADMIN, status DRAFT/PUBLISHED | DB; tên vật lý theo naming convention, không dùng tên minh họa SDD làm bằng chứng DB |
| ERD-03 | Feed public index tổ hợp | ORM có index đơn status/is_hidden/deleted_at; chưa index tổ hợp SDD | Trường đề xuất, Quân review migration và đo T16 |
| ERD-04 | Unique Tag chuẩn hóa | Có unique(normalized_name); DB chưa tự trim/lower name | Service Trường/T07 normalize; DB unique chống race (BR-10) |
| ERD-05 | Article tối đa 5 tag | PK ghép chặn cặp trùng, không chặn tag thứ 6 | Service Trường/T04, transaction + test BR-04 |
| ERD-06 | Series position | Có UNIQUE(series_id,position); chưa CHECK(position>0) | Service validate; CHECK bổ sung là đề xuất cần duyệt/migration |
| ERD-07 | Series cùng author, Published khi thêm | FK không thực thi | Service Trường/T07; giữ link khi bài về Draft theo ADR |
| ERD-08 | Vote/bookmark một user/article | Có hai unique cặp; Vote có CHECK value in (1,-1) | DB + service Nguyên; hủy vote không lưu value=0 |
| ERD-09 | Comment hai cấp, cùng Article với parent | FK chưa bảo đảm | Service Nguyên/T05, reject cấp 3; soft delete theo ADR |
| ERD-10 | Public visibility và ownership | Không phải constraint DB | Service Trường/Nguyên; predicate và count cùng policy |
| ERD-11 | Timestamp | Mixin có created/updated cho User/Article/Series/Comment/Vote; Tag/Bookmark chỉ created | DateTime(timezone=True); updated_at onupdate=now do SQLAlchemy, không phải DB trigger |
| ERD-12 | Cascade trong ERD cũ chưa nêu hết | ORM có CASCADE ở mọi FK trên | Cập nhật đối chiếu này; không ngầm thay đổi retention |

## Nghiệm thu và giới hạn kiểm tra

Đã đối chiếu tĩnh đủ 9 bảng, 13 FK, PK/unique/check và timestamp mixin với mã nguồn. Chưa chạy SQLAlchemy/PostgreSQL, chưa render Mermaid bằng engine và chưa nhận approval D02/D03/Quân. Checklist reviewer: cardinality, cascade/soft-delete, ERD-01/03/06, vị trí rule service và không lộ Draft qua count. Khi sửa schema cần Alembic migration riêng trong task triển khai, không sửa DB thủ công.

## Changes

- 03/12/2026: bổ sung bản đối chiếu D04 từ scaffold; ghi rõ constraint hiện có/dự kiến và dependency chưa duyệt.
