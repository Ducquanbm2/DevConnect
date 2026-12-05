# Rà soát baseline — Trần Nhật Trường (24120486)

> Bản ngày 03/12 dưới đây được giữ làm lịch sử. Kết luận hiện tại và trạng thái các phát hiện đã được cập nhật trong [review ngày 04/12/2026](truong-review-20261204.md), đối chiếu develop `553eff1`. Không dùng các ghi chú ADR/vote/seed còn mở bên dưới như kết luận hiện hành.

Ngày: 03/12/2026. Nguồn đối chiếu ban đầu: develop `6a61a9f07136a6ebdfa72e4acbe6e2a830b72c24` từ bản ZIP. Khi bàn giao, đã dùng checkout Git và fetch lại origin/develop `4a131b4c98498c3919fe0f8586b3b4c5b3217e05`. Đây là biên bản rà soát tài liệu/code, không phải approval trên PR hoặc xác nhận của bốn thành viên.

## D01 — Kết quả review

Đã đọc SRS §§3.2–4.3, ARCHITECTURE, SYSTEM_DESIGN, ADR-0001, Team Rules và scaffold backend.

| Mã | Phát hiện | Kết luận / xử lý cần thiết | Owner |
|---|---|---|---|
| R01 | SRS có đủ 11 US, 10 BR, 12 NFR; có UC và ma trận truy vết | Đủ inventory yêu cầu; chưa thay thế việc duyệt AC/module và test plan | Cả nhóm |
| R02 | ADR bảo vệ Draft, kể cả metadata trước Admin; SRS/kiến trúc đã đồng bộ phần cốt lõi | Giữ quyết định; thêm test public feed/detail/search/Series/count | Trường |
| R03 | Email LOWER(email) mới ở tài liệu; ORM chỉ unique trực tiếp | Cần normalize service và migration functional unique index; chưa đạt yêu cầu DB | Quân/T03 |
| R04 | Article soft delete, Tag cascade link, Series giữ membership khi về Draft | Quyết định rõ; bổ sung từ điển và API để không triển khai hard delete nhầm | Trường/D04/D05/D10 |
| R05 | ADR ghi vote cùng lựa chọn còn mở, nhưng UC-04 A1 và sequence 3.4 đã chọn hủy vote | Đề nghị Quân/Nguyên thống nhất trạng thái quyết định và AC, không tự đổi semantics tương tác | Quân/Nguyên |
| R06 | ADR cho Admin xóa comment; UC-05 A3 chỉ nêu tác giả được xóa | Cần đồng bộ UC-05 A3 với ngoại lệ Admin đã chốt; không trao quyền sửa comment | Quân/Nguyên |
| R07 | Chưa chốt ảnh /uploads có public không, ảnh Draft có riêng tư không | Cần duyệt policy trước T04; random URL không đồng nghĩa private | Quân/Trường/Việt |
| R08 | Seed/reset DB và cấp Admin ban đầu còn mở | T03/T10 chốt seed A/B/Admin ở DB test riêng, không role từ request | Quân |
| R09 | Health hiện không truy vấn DB dù thiết kế yêu cầu 503 khi DB lỗi | Ghi thiếu implementation cho T03/T09; không tuyên bố health đạt NFR-07 | Quân |
| R10 | Workbook yêu cầu đủ đầu vào được duyệt, nhưng các cổng còn chưa đạt | Không xác nhận D01/D14 hay task triển khai Done chỉ từ tài liệu hiện có | Cả nhóm |

Kết luận D01: đã rà soát và lưu phát hiện. Đề nghị xử lý R05/R06/R07/R08 và xác nhận AC/version trước khi đóng cổng yêu cầu. Không sửa ADR thành “peer approved” trong lượt này.

## D03 — Kết quả rà soát kiến trúc

- Có boundary Next.js → FastAPI → PostgreSQL và Nginx bắt buộc cho demo/release; local debug có thể dùng port trực tiếp.
- Có phân lớp Router → Service → Model/DB, schema riêng; không truy vấn DB từ frontend.
- Có danh mục module và owner; chưa thấy cây phân rã chức năng chi tiết gắn từng UC/service/API theo yêu cầu D03.
- [PR #1](https://github.com/Ducquanbm2/DevConnect/pull/1) (head `675e88e`) đã được merge vào develop tại `4a131b4` ngày 03/12/2026. D02/D06/D09 hiện nằm trong `docs/DevConnect-DesignReport.md`; bảng bàn giao của báo cáo vẫn ghi các phần cần duyệt và các đầu vào D03–D05/D07/D08/D10 còn chờ. Việc merge không thay thế xác nhận nghiệm thu từng task; chưa nhận PR D03 được bàn giao.
- Đề nghị Quân bổ sung cây phân rã và liên kết diagram/AC; R07 ảnh, mechanism seed/Admin vẫn phải chốt.

## Các review còn lại

| Task | Input cần nhận | Trạng thái thực tế lượt này |
|---|---|---|
| D06 | Từ điển Comment/Vote/Bookmark sau D04 | Đã nhận D06 trong báo cáo §4.2 qua PR #1 đã merge; field/default/FK cơ bản khớp ORM. Cần đồng bộ D04, giới hạn comment và policy xóa lá trước nghiệm thu; chưa approve |
| D07 | Từ điển User/Auth, email/index/JWT/ownership | Chưa nhận đầu ra được duyệt; chưa approve |
| D14 | D12/D13, MD+HTML và xác nhận version thiết kế | Chưa có gói bàn giao; chưa approve |
| T02 | Test plan được duyệt + ma trận 40 case | Chưa có danh mục chính thức; ID TR-CT trong T11 là tạm |
| T03 | Auth/migration/seed/test/CI/Compose | Chưa có endpoint Auth hoặc migration trong snapshot |
| T05 | Tương tác + test + PR | Chưa có implementation trong snapshot |
| T09 | Build tích hợp, CI, Compose, smoke/backup/log | Chưa có build nghiệp vụ đủ điều kiện |
| T13 | 12 case tương tác, 3 case sâu | Chưa nhận bộ case |
| T20 | PA04 MD/HTML, actual/retest/evidence | Chưa có gói nghiệm thu |

## Thay đổi

- 03/12/2026: ghi nhận review D01/D03 và các đầu vào thiếu; không thay đổi trạng thái workbook, không thay owner phê duyệt.
- 03/12/2026: cập nhật checkout Git, develop mới nhất và trạng thái PR #1 đã merge trước khi gửi PR bàn giao; code/ORM không đổi so với baseline rà soát.
