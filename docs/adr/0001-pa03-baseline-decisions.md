# ADR-0001: Baseline yêu cầu và quyết định thiết kế cho PA03

- **Trạng thái:** Ready for peer review; chưa nghiệm thu chính thức
- **Ngày cập nhật:** 2026-12-03
- **Baseline đối chiếu:** `develop@4a131b4`
- Người đề xuất: Nguyễn Đức Quân
- Reviewer: Trần Nhật Trường
- Phạm vi: D01, làm đầu vào bắt buộc cho D02, D03, Design Report và các task triển khai/kiểm thử sau đó

## Bối cảnh

SRS, tài liệu kiến trúc, System Design và code scaffold có một số điểm diễn đạt khác nhau. Nếu không chốt trước, thiết kế PA03 và code sau đó có thể dùng các quy tắc quyền, xóa dữ liệu, health check hoặc quy trình phát triển khác nhau.

## Các phương án

Các phương án được rà soát trong D01 theo SRS, BR-01 đến BR-10, NFR-01 đến NFR-12, `SYSTEM_DESIGN.md`, `ARCHITECTURE.md` và code hiện tại. Nhóm chọn phương án bảo toàn quyền riêng tư của Draft, toàn vẹn khóa ngoại và khả năng truy vết.

ADR này là bản ghi quyết định của D01. Quyết định ở đây là baseline nghiệp vụ và kiến trúc; việc code hóa, migration và kiểm thử là công việc ở các gói sau. Những điểm chưa thuộc phạm vi phiên bản 1.0 được ghi rõ là **out of scope**, không để trạng thái mơ hồ.

## Căn cứ và nguyên tắc quyết định

Các nguồn được đối chiếu:

- `docs/DevConnect-AnalysisReport.md`: US-01…US-11, BR-01…BR-10 và NFR-01…NFR-12.
- `docs/ARCHITECTURE.md`: boundary 3 tầng, bảo mật, migration, Nginx và các điểm cần chốt.
- `docs/SYSTEM_DESIGN.md`: mô hình dữ liệu, service, sequence và API contract.
- Code hiện tại trên baseline `develop@4a131b4`.

Nguyên tắc ưu tiên khi có khác biệt:

1. Bảo vệ Draft và dữ liệu cá nhân ở backend.
2. Ràng buộc quan trọng phải được bảo vệ ở PostgreSQL, không chỉ ở UI.
3. Thao tác nhiều bảng phải có transaction và có thể truy vết.
4. API phải idempotent ở những thao tác trạng thái để retry không tạo dữ liệu sai.
5. Quyết định chưa cần cho phiên bản 1.0 phải được đánh dấu rõ, không ngầm suy diễn.

## Các quyết định đã chốt

### D01-01 — Quyền truy cập Draft và vùng kiểm duyệt

- Draft chỉ được xem bởi chính owner.
- Admin không được đọc nội dung hoặc metadata của Draft người khác.
- Admin chỉ kiểm duyệt bài `PUBLISHED` hoặc `HIDDEN`.
- API công khai luôn lọc đồng thời `status = 'PUBLISHED'`, `is_hidden = false` và `deleted_at IS NULL`.

**Ảnh hưởng:** Router và service phải kiểm tra quyền ở backend. Admin Panel không được đưa Draft của người khác vào danh sách.

### D01-02 — Xóa bài viết

Bài viết dùng soft delete qua `deleted_at`. Bản ghi đã xóa không xuất hiện trong truy vấn công khai và không truy cập được qua URL công khai. Quan hệ dữ liệu chỉ bị cascade khi có thao tác xóa vật lý được migration cho phép.

### D01-03 — Xóa bình luận

- Người dùng chỉ được xóa bình luận của mình; Admin được xóa bình luận vi phạm.
- Xóa bình luận luôn là logical delete để giữ cấu trúc thảo luận và khả năng truy vết.
- Nội dung bị ẩn và hiển thị nhãn `Bình luận đã bị xóa`.
- Reply vẫn giữ được vị trí dưới bình luận gốc.
- Không cho tạo reply vào bình luận đã bị xóa.
- Nội dung sau `trim()` phải khác rỗng và không vượt quá 2.000 ký tự.

**Ảnh hưởng:** Không dùng `ON DELETE CASCADE` như cơ chế xóa nghiệp vụ bình luận. Service phải kiểm tra ownership/role và cập nhật `is_deleted` trong transaction.

### D01-04 — Chuẩn hóa email và tính duy nhất

Backend chuẩn hóa email bằng `trim().lower()` trước khi tra cứu hoặc ghi dữ liệu. PostgreSQL bảo vệ bằng functional unique index `LOWER(email)`. Migration phải kiểm tra dữ liệu trùng sau chuẩn hóa trước khi tạo index.

### D01-05 — Tag

Tên Tag được `trim()` và so sánh không phân biệt hoa thường thông qua `normalized_name`. Xóa Tag đang được sử dụng phải cảnh báo số bài, yêu cầu Admin xác nhận, sau đó chỉ cascade các dòng liên kết trong `article_tags`; không xóa bài viết.

### D01-06 — Series và bài viết

- Một Series chỉ chứa bài `PUBLISHED` thuộc chính tác giả của Series.
- Khi bài chuyển về Draft, quan hệ `SERIES_ARTICLES` và `position` được giữ lại.
- Trang Series công khai chỉ trả những bài hiện đang thỏa điều kiện public.

### D01-07 — Vote

API nhận `value = -1`, `0` hoặc `+1`.

- `-1` và `+1` là trạng thái vote muốn đặt.
- `0` là lệnh hủy vote.
- Gửi lại cùng một giá trị là idempotent, không tự hủy vote.
- Mỗi cặp `(user_id, article_id)` có tối đa một bản ghi nhờ unique constraint.
- `vote_score = COALESCE(SUM(value), 0)` và được tính trong cùng transaction trước khi trả kết quả.

Quy ước này thay thế mô tả cũ trong System Design rằng bấm lại cùng lựa chọn sẽ tự hủy vote.

### D01-08 — Bookmark

API nhận `saved: boolean` như một trạng thái đích.

- `saved = true`: tạo quan hệ nếu chưa có.
- `saved = false`: xóa quan hệ nếu có.
- Gửi lại cùng trạng thái luôn trả cùng kết quả.
- Mỗi cặp `(user_id, article_id)` có tối đa một bookmark.

### D01-09 — Health check

`GET /api/v1/health` kiểm tra cả API và PostgreSQL bằng truy vấn nhẹ. Nếu database lỗi hoặc không thể kết nối, backend trả HTTP `503` với error contract thống nhất. Frontend có health route hoặc Docker healthcheck riêng.

### D01-10 — Reverse proxy

Nginx là thành phần bắt buộc trong Demo/Release, route `/` tới Frontend và `/api` tới Backend. Dev local được phép gọi trực tiếp port Frontend/Backend để debug.

### D01-11 — Admin ban đầu

Admin ban đầu chỉ được tạo bằng seed/khởi tạo quản trị ngoài API công khai. Không nhận `role` từ request đăng ký hoặc cập nhật profile. Mật khẩu Admin lấy từ secret bắt buộc của môi trường và không có giá trị mặc định an toàn giả trong production.

### D01-12 — Seed và reset dữ liệu

- Seed dữ liệu demo là thao tác development/test, có script riêng và có thể chạy lặp lại.
- Reset database chỉ được phép ở development/test.
- Production không chạy reset và không dùng dữ liệu seed mặc định.

### D01-13 — Upload ảnh

Chỉ user đã xác thực mới upload. Backend kiểm tra phần mở rộng, MIME và magic bytes; chỉ nhận PNG, JPEG hoặc WebP, tối đa 5 MB. Tên file được sinh mới, không dùng trực tiếp tên người dùng cung cấp. File được lưu trong volume riêng, không cho thực thi và không cho directory listing. Quyền truy cập ảnh phải được kiểm tra khi gắn ảnh vào nội dung bài.

### D01-14 — Session và token

Phiên bản 1.0 dùng access JWT có thời hạn. Refresh token/session rotation nằm ngoài phạm vi nếu nhóm chưa triển khai; không được mô tả như tính năng đã có. Secret ký JWT là biến môi trường bắt buộc khi chạy ngoài development.

### D01-15 — Phân trang và lỗi API

- Danh sách dùng `page` và `page_size`.
- Mặc định `page = 1`, `page_size = 10`, tối đa `50`.
- Trang vượt phạm vi trả danh sách rỗng theo contract.
- Thành công dùng `{success, message, data}`; danh sách thêm `meta`.
- Lỗi dùng `{success: false, error: {code, message, details}}` với HTTP status phù hợp.

### D01-16 — Quy trình phát triển

Waterfall là quy trình chính thức theo các giai đoạn của môn học. Scrum-lite/sprint một tuần chỉ là cách nhóm quản lý công việc nội bộ. Một gói chỉ được nghiệm thu khi có output, reviewer khác owner, minh chứng và trạng thái duyệt.

## Ngoài phạm vi phiên bản 1.0

- Refresh token nâng cao, đăng nhập mạng xã hội và xác minh email.
- Notification, follow user và recommendation.
- Object storage production nếu chưa có hạ tầng tương ứng; development dùng local volume.
- Full-text search nâng cao ngoài tìm kiếm tiêu đề/lọc Tag đã đặc tả.

## Hệ quả và việc cần làm tiếp theo

- Cập nhật `ARCHITECTURE.md`, `SYSTEM_DESIGN.md` và Test Plan để dùng cùng các quyết định trên.
- Tạo migration cho functional unique index `LOWER(email)` và kiểm tra dữ liệu email hiện có trước khi chạy migration.
- Khi triển khai Admin Articles, chỉ truy vấn `PUBLISHED`/`HIDDEN`; không đưa Draft của người khác vào danh sách.
- Viết pytest cho quyền Draft, soft delete, Admin comment deletion, tag deletion cascade, Series giữ position và health khi DB lỗi.
- D02 dùng các quyết định về ownership, cardinality, visibility, Series, comment, vote và bookmark trong ADR này.
- D03 phải thể hiện rõ boundary và luồng dữ liệu: Frontend → Nginx → FastAPI Router → Service → SQLAlchemy/PostgreSQL.
- D04/D05/D07 phải ánh xạ các quyết định này thành ERD, constraint, schema và migration.
- D09/API phải dùng `value=0` để hủy vote và `saved: boolean` cho bookmark.
- T03 phải tạo migration cho functional unique index `LOWER(email)`, constraint/indices cần thiết và seed development.
- T09 phải kiểm tra health DB, Compose, logging, backup/restore và cả frontend/backend CI.
- T10…T18 phải có testcase cho Draft, ownership, soft delete, comment cấp 3, vote idempotency, bookmark idempotency, email normalization, upload và health khi DB lỗi.

## Tiêu chí hoàn tất D01

- [ ] Trần Nhật Trường peer-review ADR.
- [ ] Nhóm xác nhận các quyết định D01-01…D01-16.
- [ ] `ARCHITECTURE.md` và `SYSTEM_DESIGN.md` không còn mâu thuẫn với ADR.
- [ ] Design Report và Test Plan truy vết được các quyết định liên quan.
- [ ] Workbook PA03 cập nhật trạng thái, reviewer, link minh chứng và thời điểm duyệt.
