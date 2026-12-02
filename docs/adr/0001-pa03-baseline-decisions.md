# ADR-0001: Baseline yêu cầu và quyết định thiết kế cho PA03

- Trạng thái: Accepted by requester; pending peer review
- Ngày: 2026-12-02
- Người đề xuất: Nguyễn Đức Quân
- Reviewer: Trần Nhật Trường
- Phạm vi: D01, làm đầu vào cho Design Report và các task triển khai/kiểm thử sau đó

## Bối cảnh

SRS, tài liệu kiến trúc, System Design và code scaffold có một số điểm diễn đạt khác nhau. Nếu không chốt trước, thiết kế PA03 và code sau đó có thể dùng các quy tắc quyền, xóa dữ liệu, health check hoặc quy trình phát triển khác nhau.

## Các phương án

Các phương án được rà soát trong D01 theo SRS, BR-01 đến BR-10, NFR-01 đến NFR-12, `SYSTEM_DESIGN.md`, `ARCHITECTURE.md` và code hiện tại. Nhóm chọn phương án bảo toàn quyền riêng tư của Draft, toàn vẹn khóa ngoại và khả năng truy vết.

## Quyết định

1. Draft chỉ được owner xem. Admin không được đọc nội dung hoặc metadata của Draft người khác. Admin chỉ kiểm duyệt bài `PUBLISHED` hoặc `HIDDEN`.
2. Admin được xóa comment vi phạm. User chỉ được xóa comment của mình. Nếu comment có reply, dùng `is_deleted = true` và hiển thị thông báo comment đã bị xóa.
3. Bài viết dùng soft delete qua `deleted_at`. Bản ghi có `deleted_at` không xuất hiện trong truy vấn công khai và không truy cập được qua URL công khai.
4. Email được chuẩn hóa `trim().lower()` ở Backend Service và được bảo vệ bằng functional unique index `LOWER(email)` trong PostgreSQL.
5. Xóa Tag đang được sử dụng phải cảnh báo số bài, yêu cầu Admin xác nhận, sau đó xóa Tag và cascade các dòng liên kết trong `ARTICLE_TAGS`; không xóa bài viết.
6. Khi bài trong Series chuyển về Draft, bản ghi trong `SERIES_ARTICLES` và `position` được giữ lại. Tầng truy vấn công khai chỉ trả bài `PUBLISHED`, không `HIDDEN` và chưa soft delete.
7. Backend `GET /api/v1/health` kiểm tra API và PostgreSQL bằng truy vấn nhẹ; lỗi DB trả `503`. Frontend có health route hoặc Docker healthcheck riêng.
8. Nginx là thành phần bắt buộc trong kiến trúc tổng thể và Demo/Release. Dev local có thể gọi trực tiếp port Frontend/Backend để debug; Nginx được tích hợp ở giai đoạn triển khai.
9. Waterfall là quy trình chính thức theo các giai đoạn của môn học. Scrum-lite với sprint một tuần chỉ là cách nhóm quản lý công việc nội bộ.

## Hệ quả và việc cần làm tiếp theo

- Cập nhật `ARCHITECTURE.md`, `SYSTEM_DESIGN.md` và Test Plan để dùng cùng các quyết định trên.
- Tạo migration cho functional unique index `LOWER(email)` và kiểm tra dữ liệu email hiện có trước khi chạy migration.
- Khi triển khai Admin Articles, chỉ truy vấn `PUBLISHED`/`HIDDEN`; không đưa Draft của người khác vào danh sách.
- Viết pytest cho quyền Draft, soft delete, Admin comment deletion, tag deletion cascade, Series giữ position và health khi DB lỗi.
- D01 chưa chốt các điểm còn lại: vote lặp lại, cấp Admin ban đầu, seed/reset dữ liệu và quyền truy cập `/uploads`.
