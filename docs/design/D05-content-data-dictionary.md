# D05 — Từ điển dữ liệu nội dung

Owner: Trần Nhật Trường (24120486). Reviewer: Nguyễn Đức Quân. Ngày: 03/12/2026.
Nguồn: develop `6a61a9f`, SYSTEM_DESIGN §1, ADR-0001, model article/tag/series và TimestampMixin.
Trạng thái: bản nháp sẵn review; phụ thuộc D04 được duyệt. Không tuyên bố schema đã migrate.

## Quy ước

Kiểu trong các bảng là kiểu PostgreSQL tương ứng khai báo ORM. NULL khác chuỗi rỗng. “App” là SQLAlchemy client default, “DB” là server_default. Mặc định thiếu tức không khai báo default, không có nghĩa ứng dụng được tự bỏ trường NOT NULL. Integer PK tự tăng do ORM khai báo/infer; migration Quân quyết định DDL cụ thể. FK đều CASCADE khi xóa vật lý, không phải khi soft delete.

Các giới hạn DB bên dưới là hiện trạng nguồn. Các quy tắc API/nhập liệu đánh dấu “đề xuất D10” phải được duyệt trước triển khai; không biến đề xuất thành baseline đã phê duyệt.

## articles — bài viết

| Field | Kiểu | NULL | Default App / DB | Key / index | Ý nghĩa và quyền ghi |
|---|---|---|---|---|---|
| id | INTEGER | Không | Tự tăng PK | PK | Server tạo; client không ghi |
| author_id | INTEGER | Không | — / — | FK users.id, index | Lấy current_user.id khi tạo; không chuyển owner |
| title | VARCHAR(255) | Không | — / — | Index | Owner ghi; đề xuất Draft cho phép rỗng, Published phải có chữ sau trim |
| slug | VARCHAR(280) | Không | — / — | Unique, index | Server sinh; đề xuất giữ khi title đổi; conflict được xử lý theo D10 |
| summary | VARCHAR(500) | Có | — / — | — | Owner ghi tóm tắt, null để không có |
| content_markdown | TEXT | Không | — / — | — | Owner ghi Markdown; đề xuất Draft rỗng được lưu, Published phải có nội dung |
| cover_image_url | VARCHAR(500) | Có | — / — | — | Owner ghi URL hợp lệ theo D10, không đường dẫn file tùy ý |
| status | VARCHAR(16) | Không | DRAFT / DRAFT | CHECK DRAFT,PUBLISHED; index | Owner thay theo lifecycle BR-02/03 |
| is_hidden | BOOLEAN | Không | false / false | Index | Chỉ moderation Admin thay; owner không được gỡ |
| view_count | INTEGER | Không | 0 / 0 | — | Server; chưa có CHECK không âm; không tăng từ request body |
| published_at | TIMESTAMPTZ | Có | — / — | — | Server; đề xuất thời điểm lần xuất bản đầu, giữ khi về Draft |
| deleted_at | TIMESTAMPTZ | Có | — / — | Index | Server đặt khi xóa mềm; không public; không có restore endpoint baseline |
| created_at | TIMESTAMPTZ | Không | — / now() | — | TimestampMixin; server ghi |
| updated_at | TIMESTAMPTZ | Không | — / now() | — | Mixin onupdate=now() ở ORM; không DB trigger |

Quan hệ: author đúng một User; Tag qua ArticleTag 0..5 theo service; có thể xuất hiện trong nhiều Series; tương tác do Nguyên phụ trách. Public luôn lọc đồng thời status=PUBLISHED, is_hidden=false, deleted_at IS NULL, kể cả total/count. Owner quản lý bài của mình, không được client gán author_id hoặc is_hidden.

## tags — danh mục phân loại

| Field | Kiểu | NULL | Default App / DB | Key / index | Ý nghĩa và quyền ghi |
|---|---|---|---|---|---|
| id | INTEGER | Không | Tự tăng PK | PK | Server |
| name | VARCHAR(64) | Không | — / — | — | Admin ghi tên hiển thị trim; đề xuất 1..64 ký tự sau trim |
| normalized_name | VARCHAR(64) | Không | — / — | Unique, index | Server tính name.trim().lower(); kiểm cả độ dài sau lower |
| slug | VARCHAR(80) | Không | — / — | Unique, index | Server sinh; đề xuất giữ ổn định khi rename |
| description | VARCHAR(255) | Có | — / — | — | Admin ghi hoặc null |
| color_hex | VARCHAR(16) | Không, infer từ Mapped[str] | #3B82F6 / #3B82F6 | — | Admin ghi; đề xuất API chỉ nhận #RRGGBB dù DB chứa tối đa 16 |
| created_at | TIMESTAMPTZ | Không | — / now() | — | Server; bảng này không có updated_at |

BR-10: ` Python ` và `python` cùng normalized_name=`python`; DB unique chặn race. Chưa có CHECK DB bắt normalized_name đúng lower(trim(name)); service phải thực hiện. Tên khác dấu vẫn khác nhau; không tự bỏ dấu ở name. Đề xuất slug có thể có suffix để khác tag tên khác nhưng transliteration trùng.

## article_tags — liên kết bài và tag

| Field | Kiểu | NULL | Default App / DB | Key / index | Ý nghĩa |
|---|---|---|---|---|---|
| article_id | INTEGER | Không | — / — | PK ghép, FK articles.id CASCADE | Bài được gắn tag |
| tag_id | INTEGER | Không | — / — | PK ghép, FK tags.id CASCADE | Tag tồn tại |

PK(article_id,tag_id) chặn cặp trùng. Không có id/timestamp riêng. Kiểm max 5 tag duy nhất, không tự tạo Tag từ tên trong API bài viết. Đề xuất D10 từ chối ID lặp; tag không tồn tại trả lỗi, không lưu một phần Article. Việc cập nhật Article và toàn bộ liên kết chạy một transaction.

## series — chuỗi bài

| Field | Kiểu | NULL | Default App / DB | Key / index | Ý nghĩa và quyền ghi |
|---|---|---|---|---|---|
| id | INTEGER | Không | Tự tăng PK | PK | Server |
| author_id | INTEGER | Không | — / — | FK users.id CASCADE, index | Server lấy current_user.id; không chuyển owner |
| title | VARCHAR(255) | Không | — / — | — | Owner; đề xuất 1..255 ký tự sau trim |
| slug | VARCHAR(280) | Không | — / — | Unique, index | Server sinh, đề xuất giữ khi rename |
| description | TEXT | Có | — / — | — | Owner; đề xuất API tối đa 10.000 ký tự |
| created_at | TIMESTAMPTZ | Không | — / now() | — | Mixin |
| updated_at | TIMESTAMPTZ | Không | — / now() | — | Mixin; cập nhật khi thay liên kết bằng service |

Series không có status, is_hidden hoặc deleted_at. Xóa Series theo baseline sẽ xóa vật lý Series và link, không xóa Article. Không suy diễn Series có vòng đời Article. Đề xuất chỉ hiện Series có ít nhất một bài public trong danh sách công khai; detail Series rỗng trả 404. Quyết định này cần D10 review.

## series_articles — thành viên có thứ tự

| Field | Kiểu | NULL | Default App / DB | Key / index | Ý nghĩa |
|---|---|---|---|---|---|
| series_id | INTEGER | Không | — / — | PK ghép, FK series.id CASCADE | Series chứa bài |
| article_id | INTEGER | Không | — / — | PK ghép, FK articles.id CASCADE | Bài thành viên |
| position | INTEGER | Không | — / — | UNIQUE(series_id,position) | Thứ tự; đề xuất service chỉ nhận vị trí dương |

Một Article không trùng trong cùng Series, nhưng có thể ở nhiều Series. Chưa có CHECK position>0 trong ORM. Khi thêm bài mới, service kiểm Published, cùng owner và điều kiện hidden/deleted đã chốt. Reorder phải nguyên tử và không swap từng row gây unique collision tạm thời. Đề xuất khóa dòng Series, thay tập liên kết trong transaction khi client gửi danh sách đầy đủ.

## Lifecycle và invariants

| Sự kiện | Ai | Thay đổi lưu trữ | Điều kiện / public |
|---|---|---|---|
| Tạo Draft | User | author_id từ token, status DRAFT | Chỉ owner xem; max 5 tag |
| Xuất bản | Owner | status PUBLISHED; published_at theo policy chốt | title/content hợp lệ; hidden/deleted vẫn không public |
| Về Draft | Owner | status DRAFT | Giữ SeriesArticle và position theo ADR, public bỏ qua |
| Sửa Article | Owner | Nội dung/tags hợp lệ; updated_at | Không tự gỡ hidden; không đổi owner |
| Hide/unhide | Admin | is_hidden | Chỉ Article Published còn sống; không đọc Draft người khác |
| Xóa Article | Owner hoặc Admin theo route riêng | deleted_at | Không hard delete, không cascade |
| Tạo/sửa Tag | Admin | name/normalized_name/slug/màu | trim/lower, DB unique |
| Xóa Tag | Admin sau xác nhận | Xóa Tag, cascade ArticleTag | Giữ Article |
| Xóa Series | Owner | Xóa Series và SeriesArticle | Giữ Article |

Các đề xuất cần duyệt trước T04/T07: Draft tối thiểu, slug, published_at, giới hạn Text, visibility Series rỗng, nhận hidden/deleted Article khi update Series, giới hạn số bài/Series và chính sách ảnh. Phần field DB không bị thay đổi bởi các đề xuất API.

## Ví dụ và kiểm chứng

- Article Draft title="", content_markdown="": DB NOT NULL không chặn; service chấp nhận hay từ chối phải theo D10.
- Article Published title="   ": đề xuất 422 dù DB có thể lưu chuỗi này.
- tag_ids=[1,2,3,4,5]: hợp lệ nếu đủ tag; tag thứ 6: 422; [1,1]: đề xuất 422 thay vì im lặng dedup.
- Series [Article A1,A2] cùng owner, Published: thêm được; A2 về Draft: link position=2 giữ, public chỉ trả A1.
- Hai request tạo Python/python: sau normalize chỉ một bản ghi được commit, request xung đột 409.

Kiểm chứng lượt này là đối chiếu tĩnh cột/default/key với model và mixin. Chưa có PostgreSQL/migration hay test API; reviewer Quân cần xác nhận D04 và các policy trước nghiệm thu.

## Changes

- 03/12/2026: thêm từ điển đủ 5 bảng, phân biệt default App/DB, soft delete/cascade và đề xuất API cần review.
