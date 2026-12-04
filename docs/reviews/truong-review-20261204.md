# Review D01/D03 và bản nháp D06 — 04/12/2026

Reviewer: Trần Nhật Trường (24120486). Snapshot: `origin/develop@553eff1`, gồm D03/ADR tại `c7e934b`, D04 qua [PR #2](https://github.com/Ducquanbm2/DevConnect/pull/2) và D05 qua [PR #3](https://github.com/Ducquanbm2/DevConnect/pull/3). Cập nhật kết luận của [biên bản 03/12](truong-baseline-review.md); không phải xác nhận nghiệm thu của nhóm hoặc approval thay thành viên khác.

## Nguồn và giới hạn kiểm chứng

Đã đọc [SRS](../DevConnect-AnalysisReport.md) §§3.2–4.3, [ADR-0001](../adr/0001-pa03-baseline-decisions.md), [ARCHITECTURE](../ARCHITECTURE.md), [SYSTEM_DESIGN](../SYSTEM_DESIGN.md), [Design Report](../DevConnect-DesignReport.md) §§2–6 và [Team Rules](../DEVELOPMENT_PROCESS.md). Đối chiếu source model/mixin, security/config, router/health/test health, Compose, CI và frontend scaffold.

Kiểm chứng là đối chiếu tĩnh, không phải chạy nghiệp vụ/PostgreSQL/Compose/hiệu năng hoặc render Mermaid. Router chỉ đăng ký health; một test health chưa chứng minh các US đã hoạt động. Nội dung nằm trên develop không tự chứng minh từng task đã được duyệt.

## D01 — Ma trận 16 quyết định

| Quyết định | Kết quả và việc còn lại |
|---|---|
| D01-01 Draft/public | SRS/ADR/kiến trúc cùng bảo vệ Draft; public cần đủ 3 predicate. Trường/Nguyên cần test list/detail/count/Series/tương tác. |
| D01-02 Article soft delete | Khớp deleted_at và D04/D05; cascade vật lý khác xóa nghiệp vụ. T04/T07 kiểm mọi đường public. |
| D01-03 Comment | ADR/Report chốt logical delete, Admin được xóa, max 2.000 ký tự và cấm reply cha đã xóa. **Required R06:** SRS UC-05 A3 vẫn chỉ cho tác giả xóa; Quân/Nguyên đồng bộ ngoại lệ Admin. |
| D01-04 Email | Đã chốt trim/lower + unique LOWER(email); ORM hiện chỉ unique email nguyên bản. Quân/T03 cần normalize/migration/kiểm dữ liệu trùng; không còn là quyết định mở. |
| D01-05 Tag | Khớp UC-10, D04/D05: normalize, cảnh báo/xác nhận xóa, giữ Article. T07 cần kiểm race/usage/transaction. |
| D01-06 Series | Giữ membership/position khi về Draft, public bỏ bài không hợp lệ; phù hợp UC-08 A3. D10 chốt response/reorder. |
| D01-07 Vote | ADR/SDD §3.4/Report §6.3 đã dùng trạng thái đích, 0 hủy, retry +1 không hủy. **Clarify R05:** UC-04 A1 mô tả UI; ghi rõ bấm lại gửi 0, retry +1 giữ +1. Không coi đây là ADR còn mở. |
| D01-08 Bookmark | ADR/Report §6.4 dùng saved:boolean idempotent. Nguyên cập nhật diễn đạt toggle cũ trong SDD inventory khi dùng làm contract chi tiết. |
| D01-09 Health | Thiết kế query DB/503 đã rõ; scaffold vẫn trả healthy cố định. Quân/T03/T09 triển khai, không đánh dấu NFR-07 đạt. |
| D01-10 Nginx | Bắt buộc Demo/Release; direct port local phù hợp. Quân/T09 bổ sung vì Compose chưa có Nginx. |
| D01-11 Admin seed | Cơ chế cấp role đã rõ, ngoài API công khai, secret bắt buộc. Quân/T03 cần code seed/fixture và kiểm mass assignment. |
| D01-12 Seed/reset | Chốt dev/test, cấm reset production. Quân/T03 cần guard môi trường và seed lặp lại, chưa có script. |
| D01-13 Upload | Chốt auth/loại/size/MIME/magic/tên server/volume. **Required R07:** chưa rõ quyền đọc URL ảnh, quyền gắn ảnh user khác, ảnh Draft/lifecycle file; phải giải quyết trước U01/T04. |
| D01-14 JWT | Access JWT có hạn, refresh ngoài scope; có helper, chưa có Auth endpoint. Quân/T03 cần dependency active user/401 và production secret guard. |
| D01-15 API | Page/page_size 10/max50, trang vượt rỗng và envelope rõ. Đồng bộ D09/D10; ví dụ lỗi auth ở SDD §3.1 đang là dạng rút gọn. |
| D01-16 Quy trình | Waterfall theo giai đoạn, peer-review/evidence; nhóm phải xác nhận version và K/L/M trong Sheet. |

Inventory có đủ 11 US/UC, 10 BR và 12 NFR. Chưa nhận AC module và baseline được nhóm xác nhận nên không đóng cổng yêu cầu chỉ từ inventory.

| US | UC / BR | Điểm truy vết thiết kế cần kiểm chứng |
|---|---|---|
| US-01 | UC-01; BR-03/07 | D10 A01/A02; public predicate, render an toàn |
| US-02 | UC-02; BR-07 | D10 A01; q+tag/count/pagination/wildcard |
| US-03 | UC-03; BR-05 | Report §6.4; saved trạng thái đích và dữ liệu cá nhân |
| US-04 | UC-04; BR-05/09 | Report §6.3; value=0, retry, unique/score |
| US-05 | UC-05; BR-06 | Report §§4.2/6.2; cùng bài, 2 cấp, logical delete/Admin |
| US-06 | UC-06; BR-04 | D10 U01/A03; upload/editor/preview, R07 |
| US-07 | UC-07; BR-02/03/04/07 | D10 A03–A06; lifecycle/ownership/transaction |
| US-08 | UC-08; BR-08 | D10 S01–S05; eligibility/membership/navigation |
| US-09 | UC-09; BR-07 | D10 M01/M02; role/revision/audit/public exclusion |
| US-10 | UC-10; BR-10 | D10 G01/M03–M05; normalize/unique/delete links |
| US-11 | UC-11; BR-01 | ADR + Auth/User scaffold; cần D07/T03 chi tiết |

NFR-01/02 cần T02/T11/T16 về hiệu năng/pagination; NFR-03/04/05/06 cần T03…T15 về hash/auth/content/toàn vẹn; NFR-07/11/12 cần build/evidence T09/T16 về health/log/backup; NFR-08/09 cần D08 và T12/T15 về browser/UI; NFR-10 cần layer/migration/pytest/CI nghiệp vụ. Không chuyển thiết kế thành kết quả test đã pass.

## D03 — Review kiến trúc mới

| Tiêu chí | Kết quả review kỹ thuật |
|---|---|
| 3 tầng/Nginx | Có sơ đồ và phân biệt development/demo/test |
| Cây phân rã | §§2/3 có frontend/backend/schema/service/DB/migration/tests, module gắn US/BR; phát hiện cũ thiếu cây đã được xử lý |
| Public/protected | §4 có JWT/active/owner/role, đủ public predicate và cấm SQL trong Router |
| Transaction | §4.3 có Article+Tag, Series, vote/bookmark/comment; concurrency cần kiểm ở implementation |
| Security/operations | §§4.4/6 có hash/input/content/upload/secret/log/health/backup; R07 còn cần chốt |
| Truy vết | §7 có US/BR/NFR; cần nối AC/test matrix T02 khi bàn giao |

Kết luận: **đã rà soát kỹ thuật bản 553eff1, đáp ứng cấu trúc chính; chưa nghiệm thu D03 khi D01/D02 chưa được xác nhận**. Không thay Quân review D02 hoặc ghi Approved.

| ID / mức độ | Phát hiện và hành động |
|---|---|
| R07 — Required trước upload | Quân/Trường/Việt chốt read authorization cho ảnh Draft và quyền gắn ảnh. URL ngẫu nhiên không thay phân quyền. |
| R11 — Clarify trước triển khai | SDD §3.2 ghi sanitize Markdown/HTML trước insert; NFR-05 yêu cầu sanitize output. Trường/Việt/Quân thống nhất giữ Markdown gốc, render rồi sanitize output và preview cùng allowlist trong D10. |
| R12 — Nit | ARCHITECTURE §1.1 lặp header/separator, cây frontend đặt public trong src. Quân sửa header và đặt static public tại frontend/public khi chốt tài liệu. |

## D06 — Review bản nháp Report §4.2

Đã đối chiếu model/mixin: comments 8 cột, votes 6 cột, bookmarks 4 cột; 7 FK đều CASCADE vật lý; unique cặp vote/bookmark; Vote CHECK chỉ -1/+1, không lưu 0. Field/null/default/index/timestamp nhìn chung khớp source.

- Các góp ý cũ đã được xử lý ở Report: logical delete thống nhất, max 2.000 ký tự, cấm reply cha đã xóa, vote/bookmark trạng thái đích.
- **Clarify D06-01:** ORM comments.content là TEXT NOT NULL, chưa có DB CHECK trim/length. Nêu rõ trim/non-empty/max 2.000 do schema/service thực thi; không ghi như constraint DB đã tồn tại.
- **Nit D06-02:** chú thích “ADR-0001 #2” ở phần Comment đã cũ, quyết định hiện tại là D01-03.
- Chưa kiểm concurrency/DB runtime hoặc nhận xác nhận bàn giao D06. Đã rà soát bản đang có; chờ Nguyên sửa diễn đạt/bàn giao, chưa approve task.

## D04/D05 và các đầu vào còn thiếu

D04/D05 đã merge và sẵn cho Nguyên ghép D12. Đề xuất người phụ trách Sheet thêm link PR #2/#3 vào K; Quân xác nhận D04 rồi D05 tại L và kiểm M/N sau khi D02/D03 được duyệt. Không suy từ merge thành nghiệm thu.

| Task | Đầu vào chưa có tại snapshot |
|---|---|
| D07 | Report §4.3 chỉ tóm tắt User; chưa có gói từ điển/Auth hoàn chỉnh được Quân bàn giao |
| D14 | Chưa có D12/D13 hoàn chỉnh, HTML độc lập và xác nhận version/đóng góp |
| T02/T13 | Chưa có Test Plan, matrix 40 case/10 sâu hoặc 12 case tương tác được bàn giao |
| T03/T05/T09 | Chưa có Auth/migration/seed, tương tác hoặc build tích hợp nghiệp vụ |
| T04/T07 | Chờ D14/T03/T11 được duyệt và policy upload; không triển khai trước gate |
| T17/T20 | Chưa có kết quả thực thi/bug log/retest hoặc bộ PA04 để review |

## Hành động bàn giao

1. Quân/Nguyên đồng bộ SRS UC-05 về Admin (R06); Quân/Việt làm rõ mapping UI vote sang value=0 (R05).
2. Quân/Trường/Việt chốt R07/R11 trong D10, bao gồm ảnh Draft và read authorization.
3. Nguyên chỉnh D06-01/02 và ghép D04/D05/D10 sau review; Quân bàn giao D07 và xác nhận baseline/AC.
4. Lưu evidence/phê duyệt đúng owner trong Sheet, sau đó mới đóng D01/D14. Review này không xác nhận thay bốn thành viên.
