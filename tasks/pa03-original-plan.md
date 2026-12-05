# Kế hoạch hoàn thiện PA03 — Truong_PA3

Yêu cầu cập nhật của người dùng ngày 05/12/2026: tự hoàn thiện thiết kế của cả nhóm theo template giảng viên, tự kiểm tra và tích hợp để bàn giao đúng 1 Markdown + 1 HTML. Yêu cầu này mở rộng phạm vi trước đây của Trường và cho phép giải quyết các việc thiết kế liên thành viên trong nhánh Truong_PA3; không chờ các gate nội bộ PA04 để hoàn thiện Design Report.

## Nguồn và nhánh

- Đã đọc DOCX người dùng cung cấp: mục 1 Bảng đánh giá, 2 Mô hình quan niệm, 3 Kiến trúc/cây phân rã, 4 Dữ liệu/ERD/từ điển; phần giới thiệu còn yêu cầu thiết kế giao diện nên thêm mục 5 UI.
- origin không có nhánh pa3 tại lúc kiểm tra. Tạo Truong_PA3 từ develop@553eff1; đã merge các nhánh D01 review, D10 API và D08 UI. Không giả định code nằm ở một nhánh không tồn tại.
- Bốn MSSV: 24120218, 24120486, 24120245, 24120205. Người dùng xác nhận đóng góp đầy đủ và như nhau: bảng ghi 25% mỗi người, tổng 100%; không tự tạo chữ ký.
- Bộ nộp ở submissions/PA03, chỉ có hai file 24120218_24120486_24120245_24120205.md và .html. Công cụ build/check nằm ngoài thư mục nộp.

## Các bước và nghiệm thu

1. Tổng hợp nguồn và chốt các khác biệt: SRS/ADR/SDD/API/UI cùng scope. AC: không còn bảng câu hỏi chờ review trong báo cáo nộp; mọi thiết kế mới ghi rõ là thiết kế mục tiêu. Kiểm bằng ma trận quyết định và truy vết.
2. Hoàn thiện mục 1–3: danh sách nhóm, mô hình ngữ nghĩa khác ERD vật lý, kiến trúc và cây module/service/class. AC: đủ quan hệ/cardinality và đúng ba tầng. Kiểm source nghiệp vụ và sơ đồ render.
3. Hoàn thiện mục 4: từ điển toàn bộ 9 bảng nghiệp vụ, cộng metadata ảnh để giải quyết quyền ảnh Draft; ERD/constraint/FK/lifecycle/transaction/migration. AC: mọi cột trong ERD có đặc tả, mọi FK có hành vi xóa, phân biệt ORM hiện có và thiết kế bổ sung. Kiểm đối chiếu tự động model với phần core và kiểm tính nhất quán thiết kế mở rộng.
4. Hoàn thiện mục 5–6: screen map, trạng thái UI, responsive, mockup minh họa, danh mục API và sequence. AC: bao phủ 11 US, không nhầm prototype là sản phẩm đã triển khai; endpoint/body/error thống nhất. Kiểm ma trận API/UI/BR/NFR.
5. Build HTML offline: Markdown làm nguồn duy nhất, Mermaid render SVG và ảnh nhúng trực tiếp, CSS/JS nội bộ, TOC và print. AC: mở file offline không cần tải tài nguyên mạng; không link file tương đối bị thiếu.
6. Review và sửa: kiểm template coverage, JSON, heading/link, toàn bộ sơ đồ, layout desktop/mobile và console; render screenshot để xem trực tiếp. Chạy backend checks nếu môi trường hỗ trợ, không bịa chứng cứ test nghiệp vụ.
7. Bàn giao và tích hợp: commit source/builder/hai artifact, push Truong_PA3; các nhánh thiết kế đã merge vào nhánh này. AC: working tree sạch, remote SHA khớp và thư mục nộp chỉ có 1 md + 1 html. Không nộp LMS thay người dùng.

## Quyết định thiết kế để bản nộp đầy đủ

- Duy trì 9 bảng nghiệp vụ hiện có; thêm thiết kế bảng media_assets để lưu ownership ảnh, ràng buộc một ảnh local thuộc tối đa một Article (có thể dùng nhiều vị trí trong cùng bài). Ảnh của bài khác cần upload mới. Bảng/route bổ sung là thiết kế để triển khai sau, không tuyên bố migration/backend đã có.
- Ảnh chưa gắn/bài Draft chỉ owner đọc; ảnh public đọc theo trạng thái Article, hidden Published owner/Admin đọc; bài deleted không phục vụ ảnh. Không mount upload volume thành public static. JWT qua Authorization; preview private dùng authenticated blob fetch, không token trong URL.
- Không thêm trang hồ sơ công khai độc lập hoặc author-filter chưa có trong scope v1.0; AuthorSummary hiển thị inline trong bài. User tự quản lý hồ sơ qua users/me.
- Admin Tag usage_count chỉ Published chưa xóa, gồm hidden; không lộ count Draft. Server lưu Markdown gốc, render/sanitize HTML đầu ra; UI preview cùng allowlist.
- Các quy tắc vote/bookmark/comment theo ADR mới; role/owner/public enforced ở backend. Báo cáo ghi thiết kế mục tiêu, không dùng từ “đã triển khai” cho scaffold.

## Rủi ro và cách xử lý

- Không có origin/pa3: dùng nguồn thực tế trên develop và ba nhánh thiết kế; ghi provenance trong ghi chú build, không đưa lịch sử hội thoại vào báo cáo nộp.
- Mermaid/font/ảnh lỗi: render sơ đồ trước khi export và nhúng SVG/PNG; kiểm offline và screenshot các phần chính.
- Template chỉ nêu các mục: giữ đủ cấu trúc đó, thêm API/sequence/trace để thiết kế có thể triển khai, không chuyển sang làm toàn bộ PA04.
- Tỷ lệ đóng góp là thông tin người dùng xác nhận, không phải số đo từ Git; chữ ký trống theo bản điện tử.
