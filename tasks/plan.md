# Kế hoạch khắc phục PA03 — 05/12/2026

Phạm vi: đóng DR-01/02, UI-01, QA-01, APP-01…04; chuẩn hóa sơ đồ; build lại hai file nộp; review/CI và tích hợp qua Truong_PA3. Kế hoạch gốc đã hoàn thành được lưu ở pa03-original-plan.md. Review và evidence trước sửa giữ nguyên để đối chứng. Người dùng đã yêu cầu tự thực hiện/review/merge; không giả lập approval người khác.

## Quyết định

- OMG UML2.5.1 cho association/dependency/multiplicity/state/message; Crow’s Foot cho ERD. Nét identifying phải theo PK, không suy từ FK bắt buộc.
- Đường nối thẳng/vuông góc là quy tắc trình bày theo yêu cầu người dùng; không nói UML bắt buộc mọi cạnh vuông góc. Dùng layout có hỗ trợ, giữ marker/cardinality/label.
- ArticleDetail thêm viewer_state theo optional auth; Guest=null, User có user_vote/saved; dữ liệu có context không vào shared cache.
- Vòng đời biểu diễn rõ status và is_hidden; owner không có transition tự unhide.
- Chỉ đóng finding có bằng chứng sau sửa. Phần ứng dụng chưa cài đặt và giới hạn môi trường không được gọi là PASS.

## Task, phụ thuộc và nghiệm thu

| Task | Phụ thuộc / file chính | Acceptance criteria / verification |
|---|---|---|
| T1 Nguồn chuẩn và conventions | Không; docs/design/diagram-conventions.md | Bảng loại/ký hiệu/nét/mũi tên/bội số, nguồn chính thức và version công cụ; kiểm15 quan hệ FK. |
| T2 Viewer state | T1; PA03 report, content-contract, frontend-handoff | Schema Guest/User, reload/account switch, cache và ví dụ JSON; giữ30 operation; contract assertions. |
| T3 Vòng đời và quan hệ | T1; report/conventions | Hide→draft→publish vẫn hidden; chỉ Admin unhide Published; ERD identifying và class dependency đúng. Test graph semantics + xem trực tiếp. |
| T4 Responsive | T1; prototype, browser check | Không cắt nội dung Article/Admin tại375/768, code/table scroll riêng; sửa viewer320px. Đo sau transition đủ132 tổ hợp và screenshot trước/sau. |
| T5 Config/JWT | Không; config/security và2 test files | Secret dev/yếu bị chặn ngoài dev/test; JWT bắt buộc sub/role/iat/exp hợp lệ, expired/wrong algorithm bị từ chối, token đúng/Argon2 hoạt động. Pytest RED trước sửa, GREEN sau, Ruff. |
| T6 Readiness | T5; health service/endpoint/tests/session | Endpoint không SQL, SELECT1 timeout tại service; DB down503 envelope chung, ready200; không lộ connection string. Unit fake connection + CI DB thật. |
| T7 Frontend quality | Không; package/lock/eslint/tsconfig/Dockerfile | Lint thực sự kiểm TS/React; npm ci từ lockfile; typecheck/build không âm thầm sửa config. Kiểm clean install/lint/typecheck/build, phân biệt lỗi môi trường bằng control. |
| T8 Renderer chuẩn | T1/T3/T4; builder/tool setup |12 sơ đồ connection không Bézier; marker/labels không mất/xuyên node; nguồn MD và SVG cùng ngữ nghĩa. Pin renderer/layout, kiểm path và xem tất cả sơ đồ. |
| T9 Verifier đáng tin | T2/T3/T4/T8; verifier/schema/mutation script | So type/null/default/key và22 bảng MD/HTML; graph/viewer rules;12 modal Esc/Close trả SVG/focus; prototype132 case/network/console. Cả4 mutation cũ bị phát hiện, baseline PASS, fixture luôn được khôi phục. |
| T10 CI | T5/T6/T7/T9; workflow + scripts | Backend lint/tests/DB readiness, frontend lint/typecheck/build và artifact checks chạy thật. Không giảm ngưỡng/bỏ test; CI PR trên đúng SHA xanh. |
| T11 Build/review | T8/T9;2 submissions + resolution/evidence | Giữ tên MSSV,25% mỗi người, offline/diagrams/images/trace đồng bộ, không TODO. Build sạch, verifier + mutations, xem screenshot và mẫu print; review không còn P1/P2 trong phạm vi sửa. |
| T12 Tích hợp | T10/T11 | Commit theo concern, push Truong_PA3, PR develop, review/CI rồi squash merge; remote khớp và working tree sạch. Bàn giao2 file, không nộp LMS. |

Mỗi task là một thay đổi nhỏ; nếu hơn5 file độc lập thì tách commit theo concern. Tài liệu và đầu ra sinh ra được commit riêng để reviewer xem code trước artifact.

## Checkpoint

1. Sau T1–4: contract, ký hiệu và prototype có bằng chứng đúng trước/sau.
2. Sau T5–7: tests backend, frontend lint/typecheck; build được xác nhận trong môi trường phù hợp.
3. Sau T8–11: artifact và negative tests đạt; xem12 sơ đồ, review từng finding với bằng chứng đóng.
4. Sau T12: CI và remote xác nhận bản bàn giao.

## Rủi ro

- Renderer cũ không hỗ trợ orthogonal mọi loại: thử renderer/layout chính thức trong /tmp, pin phiên bản; không chỉ đổi flowchart rồi bỏ ERD/class/state.
- Node child stdout môi trường rỗng: kiểm control và CI thật; không bỏ typecheck/build hoặc báo xanh giả.
- Nguồn draft khác baseline: cập nhật canonical report/contract, giữ audit lịch sử nguyên vẹn.
- Scope phình: sửa8 finding đã nêu; không tự nhận đã triển khai29 API nghiệp vụ còn thiếu, đủ30 test nghiệp vụ hoặc đo NFR tải/backup khi chưa có evidence.
