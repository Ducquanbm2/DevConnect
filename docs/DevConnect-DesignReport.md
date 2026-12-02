# DevConnect · Báo cáo thiết kế phần mềm (PA03)

**Môn học** Nhập môn Công nghệ Phần mềm · **Người tổng hợp** Trần Văn Nguyên, 24120205

**Bản làm việc ngày 02/12/2026** · Đối chiếu mã nguồn tại `develop@6a61a9f`.

DevConnect cho phép tác giả xuất bản bài viết kỹ thuật bằng Markdown và tổ chức chúng thành chuỗi học tập. Độc giả có thể tìm bài công khai theo tiêu đề hoặc nhãn. Thành viên có thể lưu, đánh giá và thảo luận ngay trên bài đọc. Báo cáo trình bày mô hình nghiệp vụ của toàn hệ thống, cấu trúc lưu trữ và hợp đồng giữa giao diện và API cho ba loại tương tác này.

| Nội dung | Đầu vào và tình trạng bàn giao |
|---|---|
| D02 · Mô hình quan niệm | Mục 2. Quân phụ trách duyệt. ADR của D01 đang chờ Trường rà soát. |
| D06 · Dữ liệu tương tác | Mục 4.2. Đã đối chiếu ba model và lớp timestamp dùng chung. Trường phụ trách duyệt, đối chiếu lại khi bàn giao ERD D04. |
| D09 · API và tuần tự tương tác | Mục 6. Sáu thao tác ở giai đoạn thiết kế. Quân phụ trách duyệt sau khi có D03 và D06. |
| D12 · Tổng hợp báo cáo | Các mục kiến trúc, ERD, dữ liệu còn lại và UI tổng hợp từ tài liệu hiện có. Cần ghép bản bàn giao D03–D05, D07, D08, D10 và xác nhận của nhóm trước khi chốt. |

## 1. Bảng đánh giá thành viên

| MSSV | Họ tên | Phần được giao trong PA03 | % đóng góp thực tế | Chữ ký |
|---|---|---|---|---|
| 24120218 | Nguyễn Đức Quân | Baseline yêu cầu, kiến trúc, User/Auth, duyệt và nộp | Chờ xác nhận | |
| 24120486 | Trần Nhật Trường | ERD, dữ liệu nội dung, API nội dung và quản trị | Chờ xác nhận | |
| 24120245 | Trần Lê Đức Việt | Giao diện, xuất HTML và kiểm tra hiển thị | Chờ xác nhận | |
| 24120205 | Trần Văn Nguyên | Mô hình quan niệm, dữ liệu và API tương tác, tổng hợp Markdown | Chờ xác nhận | |

## 2. Mô hình quan niệm · D02

Một tài khoản có thể đồng thời là tác giả của bài này và độc giả của bài khác. Khách có thể đọc bài công khai. Quyền quản trị là vai trò của tài khoản. Sơ đồ thể hiện các khái niệm nghiệp vụ trước khi chọn cách lưu khóa hoặc bảng liên kết.

```mermaid
classDiagram
    class ThanhVien["Thành viên"]
    class BaiViet["Bài viết"]
    class Nhan["Nhãn"]
    class ChuoiBai["Chuỗi bài"]
    class BinhLuan["Bình luận"]
    class PhieuDanhGia["Phiếu đánh giá"]
    class LuotLuu["Lượt lưu"]
    ThanhVien "1" --> "0..*" BaiViet : viết
    ThanhVien "1" --> "0..*" ChuoiBai : biên soạn
    BaiViet "0..*" -- "0..5" Nhan : gắn nhãn
    ChuoiBai "0..*" -- "0..*" BaiViet : sắp thứ tự
    ThanhVien "1" --> "0..*" BinhLuan : viết
    BaiViet "1" --> "0..*" BinhLuan : có thảo luận
    BinhLuan "0..1" <-- "0..*" BinhLuan : trả lời bình luận gốc
    ThanhVien "1" --> "0..*" PhieuDanhGia : chọn mức đánh giá
    BaiViet "1" --> "0..*" PhieuDanhGia : nhận đánh giá
    ThanhVien "1" --> "0..*" LuotLuu : đánh dấu để đọc lại
    BaiViet "1" --> "0..*" LuotLuu : được lưu
```

- Mỗi bài và mỗi chuỗi có đúng một tác giả. Tác giả chỉ thêm bài đã xuất bản của mình vào chuỗi. Khi bài trở về nháp, hệ thống giữ vị trí để khôi phục thứ tự khi xuất bản lại. Chỉ các bài còn công khai xuất hiện với độc giả (BR-02, BR-03, BR-07, BR-08).
- Mỗi bài có từ 0 đến 5 nhãn. Một nhãn có thể dùng lại trên nhiều bài. Tên nhãn được chuẩn hóa để tránh hai nhãn chỉ khác chữ hoa/thường hoặc khoảng trắng (BR-04, BR-10).
- Mỗi bình luận thuộc một thành viên và một bài. Bình luận gốc có thể có nhiều trả lời. Mỗi trả lời có đúng một cha là bình luận gốc của cùng bài và kết thúc luồng ở cấp hai (BR-06).
- Với cùng cặp thành viên–bài viết có tối đa một phiếu và một lượt lưu. Hai hành động độc lập. Chỉ phiếu đóng góp vào điểm công khai, danh sách bài đã lưu thuộc riêng từng thành viên (BR-05, BR-09).

## 3. Thiết kế kiến trúc

```text
DevConnect
├── Giao diện · Next.js 16
│   ├── Tra cứu và đọc bài, hồ sơ, chuỗi bài
│   ├── Bình luận, đánh giá, lưu bài
│   └── Soạn bài, quản lý nội dung và kiểm duyệt
├── API REST · FastAPI
│   ├── Auth/User · danh tính, JWT và quyền
│   ├── Article/Search/Upload · nội dung, tìm kiếm và ảnh
│   ├── Tag/Series/Admin · phân loại, thứ tự và kiểm duyệt
│   └── Comment/Vote/Bookmark · thảo luận và tương tác cá nhân
└── Dữ liệu · PostgreSQL 15
    ├── Người dùng, bài viết, nhãn và chuỗi
    └── Bình luận, phiếu đánh giá và bài đã lưu
```

Trong bản Demo/Release, Nginx chuyển yêu cầu web tới Next.js và yêu cầu `/api` tới FastAPI. Trình duyệt gọi REST bằng JSON. Router nhận đầu vào qua schema Pydantic, chuyển danh tính đã xác thực và dữ liệu sang service. Service kiểm tra quyền, áp dụng quy tắc và quản lý giao dịch. Model SQLAlchemy ánh xạ dữ liệu sang PostgreSQL. Ví dụ khi xóa bình luận, service so sánh tác giả bình luận với người gọi hoặc xác minh quyền kiểm duyệt trước khi ghi. Việc ẩn nút trên giao diện chỉ hỗ trợ trải nghiệm.

Backend có sẵn model, định dạng phản hồi và router health. Hàm health tại phiên bản đối chiếu trả trạng thái ứng dụng cố định. ADR yêu cầu bổ sung phép thử kết nối DB và trả 503 khi DB lỗi. Frontend đã có trang khung và Axios client đính kèm Bearer token. Sơ đồ lớp của các service Auth, Article, Interaction và Admin nằm ở mục 2 của [thiết kế hệ thống](SYSTEM_DESIGN.md).

Các hợp đồng thiết kế liên quan gồm `GET /articles?q=&tag=` cho danh sách công khai, `GET /me/articles` cho bài của tác giả, `PUT /series/{id}` cho sắp xếp chuỗi và `PATCH /admin/articles/{id}/moderation` cho kiểm duyệt. Cả bốn dùng tiền tố `/api/v1`. Chỉ chủ sở hữu được sửa bài và chuỗi. Admin chỉ kiểm duyệt bài đã xuất bản hoặc bị ẩn. Bảng endpoint đầy đủ là đầu vào để Trường bàn giao D10. [Danh mục API, mục 4](SYSTEM_DESIGN.md)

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

### 4.2. Đặc tả dữ liệu tương tác · D06

Kiểu dữ liệu dưới đây dùng tên PostgreSQL. PK là khóa chính, FK là khóa ngoại. Tất cả FK trong ba bảng đều có chỉ mục và khai báo `ON DELETE CASCADE` khi bản ghi đích bị xóa vật lý. Việc tác giả xóa bài theo nghiệp vụ chỉ đặt `articles.deleted_at`. Các tương tác còn lưu được lọc theo quyền hiển thị của bài.

**Bình luận · `comments`**

| Cột | Kiểu | Cho NULL | Giá trị mặc định / khóa | Ý nghĩa |
|---|---|---|---|---|
| id | INTEGER | Không | PK, tự tăng | Định danh bình luận. |
| article_id | INTEGER | Không | FK → articles.id | Bài đang thảo luận. |
| user_id | INTEGER | Không | FK → users.id | Thành viên gửi bình luận. |
| parent_id | INTEGER | Có | FK → comments.id, bỏ trống là NULL | NULL cho bình luận gốc. Với trả lời, trỏ tới bình luận gốc cùng bài. |
| content | TEXT | Không | — | Nội dung sau khi cắt khoảng trắng hai đầu. Service kiểm tra rỗng và giới hạn độ dài. |
| is_deleted | BOOLEAN | Không | false | Đánh dấu bình luận đã xóa để giữ các trả lời. |
| created_at | TIMESTAMPTZ | Không | now() | Thời điểm đăng. |
| updated_at | TIMESTAMPTZ | Không | now() khi tạo | Thời điểm cập nhật gần nhất, SQLAlchemy đặt now() khi cập nhật. |

FK tự tham chiếu kiểm tra sự tồn tại của cha. Service còn phải kiểm tra cha thuộc cùng bài, có `parent_id IS NULL` và có thể nhận trả lời. Yêu cầu vượt cấp bị từ chối trước khi ghi. Khi xóa bình luận có trả lời, đặt `is_deleted=true`, trả nhãn “Bình luận đã bị xóa” và giữ các trả lời đọc được. Cần tuần tự hóa kiểm tra và ghi trên bình luận cha khi có yêu cầu trả lời và xóa đồng thời. [Mô hình Comment](../backend/app/models/comment.py) · [Quyết định D01](adr/0001-pa03-baseline-decisions.md)

**Phiếu đánh giá · `votes`**

| Cột | Kiểu | Cho NULL | Giá trị mặc định / khóa | Ý nghĩa |
|---|---|---|---|---|
| id | INTEGER | Không | PK, tự tăng | Định danh phiếu. |
| user_id | INTEGER | Không | FK → users.id | Người đánh giá. |
| article_id | INTEGER | Không | FK → articles.id | Bài nhận phiếu. |
| value | SMALLINT | Không | CHECK cho phép −1 hoặc +1 | Downvote hoặc upvote. |
| created_at | TIMESTAMPTZ | Không | now() | Thời điểm tạo phiếu. |
| updated_at | TIMESTAMPTZ | Không | now() khi tạo | Thời điểm đổi lựa chọn, cập nhật qua SQLAlchemy. |

`uq_votes_user_article` bảo vệ cặp `(user_id, article_id)`. Đổi lựa chọn cập nhật cùng một dòng. Hủy xóa dòng. Giá trị 0 chỉ dùng ở API. Điểm công khai được tính bằng `COALESCE(SUM(value), 0)` trên bài tại thời điểm truy vấn. Ví dụ, đổi phiếu từ +1 sang −1 làm điểm giảm 2. [Mô hình Vote](../backend/app/models/vote.py)

**Bài đã lưu · `bookmarks`**

| Cột | Kiểu | Cho NULL | Giá trị mặc định / khóa | Ý nghĩa |
|---|---|---|---|---|
| id | INTEGER | Không | PK, tự tăng | Định danh lượt lưu. |
| user_id | INTEGER | Không | FK → users.id | Chủ danh sách cá nhân. |
| article_id | INTEGER | Không | FK → articles.id | Bài được đánh dấu. |
| created_at | TIMESTAMPTZ | Không | now() | Thời điểm lưu, dùng sắp xếp danh sách. |

`uq_bookmarks_user_article` bảo vệ cặp `(user_id, article_id)`. Bỏ lưu xóa đúng dòng của người gọi. Hai người có thể lưu cùng một bài. Danh sách cá nhân chỉ đọc những dòng gắn với danh tính từ JWT. [Mô hình Bookmark](../backend/app/models/bookmark.py) · [Khai báo timestamp](../backend/app/db/base.py)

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

## 6. Đặc tả API và sơ đồ tuần tự tương tác · D09

### 6.1. Quy ước hợp đồng

Các đường dẫn dưới đây nối sau `/api/v1`. Router ở phiên bản đối chiếu chỉ đăng ký health. Tên trường phản hồi chi tiết, cách phân trang luồng bình luận và cách truyền trạng thái mong muốn là đề xuất bàn giao cho frontend và backend. Danh tính người thao tác lấy từ Bearer JWT. Mọi truy vấn bài công khai cùng áp dụng `status='PUBLISHED' AND is_hidden=false AND deleted_at IS NULL` (BR-07). Quyền tác giả xem bản nháp qua trang quản lý là luồng riêng.

| Phương thức và đường dẫn | Quyền và dữ liệu gửi | Kết quả thành công | Lỗi đặc thù |
|---|---|---|---|
| GET `/articles/{id}/comments` | Công khai. Query page, page_size. Đề xuất thêm parent_id khi tải các reply của một gốc. | 200. Một trang bình luận gốc hoặc một trang reply của gốc đã chọn. Sắp xếp theo created_at rồi id tăng dần. | 404 bài không công khai hoặc cha ngoài bài. 422 tham số sai. |
| POST `/articles/{id}/comments` | Thành viên. JSON gồm content và parent_id tùy chọn. | 201. Bình luận vừa tạo với id, parent_id, content, author, created_at. | 422 rỗng/quá dài. 404 bài hoặc cha không tìm được trong bài. 400 trả lời cấp hai hoặc cha đã bị xóa. |
| DELETE `/comments/{id}` | Tác giả bình luận hoặc Admin kiểm duyệt nội dung vi phạm. Không có body. | 200. Trả id và trạng thái đã xóa. Giữ vị trí gốc có reply. Đề xuất xóa vật lý khi là lá. | 403 sai chủ sở hữu/quyền. 404 bình luận không tồn tại hoặc ngoài phạm vi nhìn thấy của người gọi. |
| POST `/articles/{id}/vote` | Thành viên. JSON value nhận −1, 0, +1. | 200. user_vote là lựa chọn sau thao tác (0 nếu đã hủy), vote_score là điểm bài. | 422 giá trị ngoài miền. 404 bài không thể tương tác. |
| POST `/articles/{id}/bookmark` | Thành viên. Đề xuất JSON saved kiểu boolean, true để lưu, false để bỏ. | 200. article_id và saved sau thao tác. Gửi lại cùng trạng thái cho cùng kết quả. | 422 thiếu/sai kiểu saved. 404 khi lưu bài không công khai. |
| GET `/me/bookmarks` | Thành viên. Query page, page_size. | 200. Chỉ danh sách của người gọi, mới lưu trước, dùng id để phân thứ tự khi trùng thời gian. | 401 JWT hết hạn. 422 tham số sai. |

Mọi thao tác yêu cầu đăng nhập trả 401 khi thiếu hoặc hết hạn token. Với bình luận do người khác viết trên bài công khai, tác giả **bài viết** cũng nhận 403 khi xóa nếu họ thiếu quyền kiểm duyệt. Admin không được dùng đường dẫn bình luận để truy ra Draft của người khác.

**Ví dụ dữ liệu trao đổi** (ID và thời gian minh họa). Với POST bình luận, client gửi `{"content":"Ví dụ này chạy trên Python nào?","parent_id":null}`. API trả 201 với cấu trúc sau.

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

| Trường hợp | Request | Phần data hoặc error trong phản hồi |
|---|---|---|
| Trả lời bình luận 73 | POST comments, `{"content":"Python 3.11","parent_id":73}` | 201, bình luận mới có parent_id bằng 73. |
| Gửi trả lời vào bình luận cấp hai | POST comments với parent_id là ID của reply | 400, `{"code":"BUSINESS_RULE_VIOLATION","message":"Chỉ hỗ trợ bình luận tối đa hai cấp.","details":null}`. |
| Xóa gốc có trả lời | DELETE comments/73 | 200, `{"id":73,"is_deleted":true}`. Khi đọc lại, gốc đã ẩn nội dung, danh sách replies còn nguyên. |
| Đổi phiếu +1 thành −1 khi bài đang có 5 điểm | POST vote, `{"value":-1}` | 200, `{"user_vote":-1,"vote_score":3}`. |
| Hủy phiếu trên | POST vote, `{"value":0}` | 200, `{"user_vote":0,"vote_score":4}` nếu chưa có thao tác khác. |
| Lưu rồi bỏ lưu bài 42 | POST bookmark, lần lượt `{"saved":true}` và `{"saved":false}` | 200, lần lượt `{"article_id":42,"saved":true}` và `{"article_id":42,"saved":false}`. |
| Xem bài đã lưu | GET me/bookmarks?page=1&page_size=10 | Mỗi phần tử gồm article_id, saved_at và article (slug, title) nếu còn công khai. Với bài mất quyền xem, article=null và chỉ dùng article_id đã lưu để bỏ lưu. |

Danh sách trả `{"success":true,"data":[],"meta":{"page":1,"page_size":10,"total_items":0,"total_pages":0}}` khi rỗng. Mặc định page=1, page_size=10, tối đa 50. Trang dương vượt phạm vi trả danh sách rỗng và tổng thật. Với GET comments, mỗi gốc có thêm `is_deleted` và `reply_count`. Khi mở luồng, UI gửi `?parent_id=73&page=1` để lấy reply có thông tin tác giả, nội dung và thời gian. total_items đếm số gốc hoặc số reply trong luồng đã chọn. Cách này giữ giới hạn 50 ngay cả khi một gốc có hàng trăm reply. Với lỗi, trường error nằm cạnh `success:false`. [Router hiện tại](../backend/app/api/v1/router.py) · [Schema chung](../backend/app/schemas/common.py) · [Bộ xử lý lỗi](../backend/app/main.py)

### 6.2. Bình luận hai cấp

```mermaid
sequenceDiagram
    participant UI as Trang bài viết
    participant API as CommentRouter
    participant S as InteractionService
    participant DB as PostgreSQL
    UI->>API: POST comments (JWT, content, parent_id)
    API->>S: Chuyển người dùng và dữ liệu hợp lệ
    S->>DB: Đọc bài công khai, kiểm tra cha trong cùng bài
    alt Bài hoặc cha không truy cập được
        S-->>API: Không tìm thấy tài nguyên
        API-->>UI: 404
    else Cha là reply hoặc đã bị xóa
        S-->>API: Vi phạm điều kiện trả lời
        API-->>UI: 400, giữ nội dung đang soạn
    else Bình luận gốc hoặc trả lời hợp lệ
        S->>DB: Ghi bình luận và commit
        DB-->>S: Bình luận mới, tác giả và thời gian
        S-->>API: Bình luận đã lưu
        API-->>UI: 201, chèn vào đúng luồng
    end
```

Trước khi ghi, backend trim và từ chối nội dung rỗng hoặc quá dài (422). Giới hạn ký tự cụ thể còn cần thống nhất để bộ đếm UI và schema dùng cùng giá trị. Nội dung bình luận được hiển thị dưới dạng văn bản an toàn. Khi xóa gốc có trả lời, bản ghi đánh dấu xóa phải che cả nội dung cũ trong phản hồi API.

### 6.3. Đánh giá bài viết

```mermaid
sequenceDiagram
    participant UI as Nút đánh giá
    participant API as VoteRouter
    participant S as InteractionService
    participant DB as PostgreSQL
    UI->>API: POST vote (JWT, value)
    API->>S: Đặt lựa chọn cho người gọi
    S->>DB: Mở giao dịch và kiểm tra bài công khai
    alt value bằng 0
        S->>DB: Xóa phiếu của người gọi nếu có
    else value bằng +1 hoặc -1
        S->>DB: Thêm hoặc cập nhật theo khóa (user_id, article_id)
    end
    S->>DB: Tính SUM(value) của bài rồi commit
    S-->>API: Lựa chọn và điểm sau thao tác
    API-->>UI: 200, cập nhật nút và điểm
```

**Quy ước đề xuất để duyệt.** UC-04 mô tả bấm lại nút đang chọn để hủy. Sơ đồ cũ trong System Design cho phép server tự đảo trạng thái khi nhận lại cùng giá trị, còn ADR-0001 ghi nhận quyết định này đang mở. Đề xuất để UI gửi `value=0` khi người dùng bấm lại, còn server hiểu mỗi request là trạng thái đích. Nhờ đó, gửi lại một request `+1` do mất phản hồi vẫn giữ một phiếu +1. Hủy khi chưa có phiếu trả 200 với user_vote=0. Service dùng upsert theo khóa duy nhất, tính điểm trong giao dịch và chỉ trả thành công sau commit.

### 6.4. Lưu và bỏ lưu bài

```mermaid
sequenceDiagram
    participant UI as Bài viết hoặc danh sách đã lưu
    participant API as BookmarkRouter
    participant S as InteractionService
    participant DB as PostgreSQL
    UI->>API: POST bookmark (JWT, saved)
    API->>S: Đặt trạng thái lưu cho người gọi
    alt saved là true
        S->>DB: Kiểm tra bài công khai, thêm nếu chưa có
    else saved là false
        S->>DB: Xóa theo user_id và article_id nếu có
    end
    DB-->>S: Hoàn tất giao dịch
    S-->>API: Trạng thái sau thao tác
    API-->>UI: 200, cập nhật nút lưu
    UI->>API: GET me/bookmarks (JWT, page, page_size)
    API->>S: Lấy trang của người gọi
    S->>DB: Đọc bookmark cá nhân và lọc metadata bài theo quyền
    S-->>API: Các mục đã lưu và tổng số
    API-->>UI: 200, danh sách và meta
```

UC-03 yêu cầu thao tác lưu lặp lại an toàn. Body `saved` là đề xuất cụ thể hóa route POST hiện có trong thiết kế. Khi lưu, chèn có xử lý xung đột dựa trên khóa duy nhất. Khi bỏ lưu, xóa theo cặp chủ sở hữu–bài viết và trả cùng kết quả nếu quan hệ đã mất. Cách này cho phép dọn bài đã ẩn khỏi danh sách mà không tiết lộ tiêu đề, slug, tác giả hoặc nội dung.

### 6.5. Truy vết và các điểm cần chốt

| Chức năng | Yêu cầu và quy tắc | Dấu hiệu thiết kế đáp ứng |
|---|---|---|
| Bookmark | US-03 / UC-03 / F-BOOKMARK-01 · BR-05 · NFR-02, 04, 06 | Khóa duy nhất, danh sách theo JWT, phân trang và phân biệt lưu với bỏ lưu. |
| Vote | US-04 / UC-04 / F-VOTE-01 · BR-05, 09 · NFR-04, 06, 11 | Một phiếu cho một cặp, đổi/hủy trong giao dịch, điểm tính từ phiếu hiện hữu. Log method, path, status, thời gian và request ID, loại token khỏi log. |
| Bình luận | US-05 / UC-05 / F-CMT-01 · BR-06 · NFR-04, 05, 06, 09 | Kiểm tra cha và quyền xóa ở service, hiển thị an toàn, báo lỗi cạnh ô nhập và giữ nội dung người dùng. |

Quân và Trường cần xác nhận cách gửi trạng thái đích cho vote/bookmark, giới hạn độ dài bình luận và chính sách xóa bình luận lá khi duyệt hợp đồng. Khi có bản D08 của Việt, Nguyên sẽ ghép luồng màn hình đã bàn giao vào mục 5. Bản HTML và bước kiểm tra hiển thị thuộc D11/D13.

**Tài liệu đối chiếu.** [SRS, use case và ma trận truy vết](DevConnect-AnalysisReport.md) · [Kiến trúc](ARCHITECTURE.md) · [Thiết kế hệ thống](SYSTEM_DESIGN.md) · [Quy trình và quy ước API](DEVELOPMENT_PROCESS.md) · [Phân công PA03](../outputs/pa03-pa04-20261201/DevConnect_PhanCong_PA03_PA04.xlsx).
