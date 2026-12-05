# Self-review PA03 — 05/12/2026

Phạm vi được người dùng cập nhật: hoàn thiện toàn bộ Design Report theo template, tự kiểm tra và tích hợp trên Truong_PA3 để có một Markdown/một HTML nộp. Đây là tự review kỹ thuật theo yêu cầu, không giả lập approval/chữ ký của thành viên khác hoặc xác nhận đã nộp LMS.

## Kết quả

| Chiều review | Bằng chứng / kết luận |
|---|---|
| Đúng yêu cầu | Template DOCX có bảng thành viên, mô hình quan niệm, cây phân rã kiến trúc, ERD và từ điển từng cột; phần giới thiệu nêu UI. Bộ nộp có đủ 5 nhóm nội dung, thêm API/sequence/trace, đúng 1 md + 1 html tên bốn MSSV. |
| Nội dung và kiến trúc | Phân biệt mô hình ngữ nghĩa với ERD, đúng Next.js→FastAPI→PostgreSQL, boundary Router/Schema/Service/Model, transaction/ownership/public predicate. Core schema đối chiếu 9 bảng/62 cột/13 FK; media_assets/read route ghi rõ là thiết kế bổ sung, không giả đã migrate. |
| Nhất quán bảo mật | Draft owner-only, Admin đọc hidden Published nhưng không Draft người khác; ảnh local có metadata/controlled read, cache no-store và blob preview; Tag count không lộ Draft, output sanitize. Vote/bookmark trạng thái đích, comment logical delete/Admin đồng bộ SRS. |
| Độ rõ và scope | Báo cáo nộp không có câu hỏi Q1–Q7, nhãn chờ review hay placeholder nội dung; không hứa public-profile API chưa có. Tỷ lệ 25%/người theo xác nhận người dùng; chữ ký trống. Prototype và mục tiêu NFR không bị trình bày như kết quả runtime. |
| Hiển thị và offline | Render 12 Mermaid thành SVG, tách namespace ID để không xung đột; 7 ảnh UI nhúng. Chrome offline có 0 request HTTP, 0 lỗi console; anchor/ảnh/zoom pass, body không tràn ở 1440/768/375. |

Đã xem trực tiếp screenshot desktop cover, dictionary, UI, mobile cover, contact sheet toàn bộ 12 sơ đồ và bản đầy đủ ERD core/sequence upload. Bố cục và chữ đọc được; các sơ đồ có nút phóng to. Chữ trong bảng/ảnh UI có thể cuộn/zoom khi màn hình nhỏ. Chi tiết máy kiểm nằm ở pa03-validation.json.

## Vấn đề đã phát hiện và sửa

1. Dấu chấm phẩy trong message sequence bị Mermaid hiểu như kết thúc statement: đổi nội dung message, render lại đủ 12 sơ đồ.
2. Mermaid dùng lại marker/node ID giữa nhiều SVG: namespace theo sơ đồ và giữ tham chiếu CSS/marker/aria đồng bộ. Zoom di chuyển SVG vào dialog rồi trả về, không clone thành DOM ID trùng.
3. Prototype Tag ghi “số bài công khai” và TAG_NAME_CONFLICT: đổi thành Published chưa xóa trong phạm vi Admin (gồm hidden), không lộ Draft; mã lỗi TAG_NAME_EXISTS khớp contract.
4. SRS UC-04/05 diễn đạt cũ: làm rõ UI bấm lại vote gửi0; API retry không hủy; Admin được logical delete comment.
5. Tài liệu Architecture lặp header và đặt public sai trong src: sửa header và vị trí frontend/public.

## Kết luận

**Đạt yêu cầu bộ artifact Design Report để bàn giao nộp.** Không còn lỗi chặn trong phạm vi tài liệu/HTML được kiểm. Triển khai ứng dụng và evidence PA04 là giai đoạn khác; không báo đã chạy business tests, DB, Compose, browser matrix đầy đủ hoặc đo hiệu năng. Nhóm chỉ cần nộp hai file trong submissions/PA03; thao tác nộp LMS do một thành viên thực hiện.
