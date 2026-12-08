# DevConnect · Báo cáo kế hoạch kiểm thử và ma trận truy vết PA04

**Người lập:** Trần Văn Nguyên · MSSV 24120205  
**Ngày lập:** 08/12/2026 · **Phiên bản:** 0.2, trình review  
**Căn cứ:** SRS DevConnect, ADR-0001 (D01-01…D01-16), báo cáo thiết kế PA03 v1.1 đã nộp và bảng phân công PA04 của nhóm.

| Đầu ra | Nội dung bàn giao | Người review | Trạng thái |
|---|---|---|---|
| T01 · Test Plan | Phạm vi (kèm Out of Scope), môi trường, dữ liệu, mức ưu tiên, quy tắc xử lý lỗi theo mức độ, điều kiện bắt đầu và kết thúc | Nguyễn Đức Quân | Trình Quân duyệt Test Plan (ưu tiên, ngưỡng lỗi và exit criteria) |
| T02 · Danh mục ca và ma trận truy vết | 40 ca dự kiến có gắn mức ưu tiên, 10 ca chọn đặc tả sâu, ánh xạ hai chiều với 11 US, 10 BR và 12 NFR | Trần Nhật Trường | Bản dự thảo cho Trường review độ bao phủ sau khi Quân duyệt T01 |

## T01 · Kế hoạch kiểm thử

### 1. Mục tiêu và phạm vi

Mục tiêu của PA04 là xác định người dùng có thể thực hiện các luồng đọc, viết và tương tác trên cùng một build, với đúng quyền và dữ liệu nhất quán giữa giao diện, API và PostgreSQL. Ví dụ, khi A đổi phiếu từ +1 sang −1, bản ghi trong DB, điểm API trả về và nút đang chọn sau khi tải lại phải phản ánh cùng một thao tác.

| Phạm vi | Cách kiểm chứng | Minh chứng cần lưu |
|---|---|---|
| Tài khoản và quyền | So sánh cùng thao tác ở phiên khách, A, B, tài khoản bị vô hiệu hóa (`is_active=false`) và Admin. Kiểm riêng quyền đọc Draft, cập nhật hồ sơ và kiểm duyệt. | HTTP status, trường trả về và danh tính thử nghiệm đã ẩn thông tin đăng nhập |
| Nội dung và tương tác | Đọc/tìm bài, soạn Markdown, upload, xuất bản, Series, Tag, kiểm duyệt, bookmark, vote và bình luận. Đối chiếu dữ liệu trước/sau, kể cả khi yêu cầu lặp hoặc bị từ chối. | Request/response, kết quả đọc lại và dữ liệu DB liên quan |
| Giao diện | Theo dõi toàn bộ luồng từ thao tác đến kết quả trên màn hình. Kiểm bàn phím, focus, thông báo lỗi, chống XSS và khả năng giữ nội dung form. | Phiên bản browser, kích thước cửa sổ, ảnh và bước tái hiện |
| Vận hành và chất lượng kỹ thuật | Đo hiệu năng, kiểm readiness qua Nginx/Compose, log, độ bền volume, backup/restore. Đối chiếu migration, phân lớp, pytest, CI và PR với cùng commit. | Cấu hình đo, số liệu, log, liên kết CI/PR và kết quả đọc lại bài cùng ảnh sau restore |

**Ngoài phạm vi phiên bản 1.0 (Out of Scope):** Theo ADR-0001 và PA03 v1.1 §7.3, PA04 không kiểm thử các tính năng nằm ngoài v1.0 gồm: refresh token / thu hồi phiên phía server, đăng nhập mạng xã hội, xác minh email, thông báo (notification), theo dõi tác giả (follow), gợi ý bài, trang hồ sơ công khai riêng, khôi phục bài đã xóa mềm, full-text search ngoài tìm kiếm tiêu đề/lọc Tag và lưu trữ ảnh trên object storage production.

### 2. Môi trường, công cụ và dữ liệu

Dùng build T09 chạy bằng Docker Compose theo đúng kiến trúc Demo/Release **Next.js 16 → Nginx (reverse proxy `/` và `/api`) → FastAPI → PostgreSQL 15** (theo ADR-0001 D01-10; phát triển local có thể gọi trực tiếp port Frontend/Backend để debug nhưng nghiệm thu tích hợp và vận hành phải kiểm qua Compose có Nginx). Ghi mã commit, phiên bản migration/seed, cấu hình máy demo và phiên bản công cụ vào mỗi lần chạy. Dùng DB và volume kiểm thử riêng để có thể lặp lại cùng điều kiện đầu.

- **Công cụ kiểm thử:** `pytest` + HTTP client (`httpx`/`TestClient`) cho unit/API/tích hợp (`T05`, `T14`); truy vấn `psql` đối chiếu trạng thái PostgreSQL; công cụ đo tải đồng thời (Locust/k6 hoặc script đồng thời cố định cấu hình) cho `NFR-01` (`T16`); `pg_dump`/`pg_restore` cùng bản sao volume `/uploads` cho `NFR-12`; hai phiên bản gần nhất của Chrome, Firefox, Edge cho `T15`.

| Bộ dữ liệu | Cách chuẩn bị | Ca sử dụng tiêu biểu |
|---|---|---|
| Danh tính | Một phiên khách, hai tài khoản thường A/B, một tài khoản bị vô hiệu hóa (`is_active=false`) và một Admin. A và B sở hữu dữ liệu khác nhau. Chuẩn bị cả phiên có token hết hạn. | Q02, Q03, TR03, NG04, NG12 |
| Bài và tương tác | Ít nhất hai bài công khai, một Draft của A, một bài bị ẩn, một bài xóa mềm. Dành một bài P có điểm 0 cho vote, một luồng có gốc và reply cho comment, và 11 bookmark của A cho phân trang. Khôi phục trạng thái đầu trước từng ca. | TR01, NG01, NG02, NG04, NG06, NG11 |
| Nội dung, an toàn và tệp | Chuẩn bị Tag trùng sau trim/lower, danh sách 5 và 6 Tag, Series có thứ tự, bài của hai chủ khác nhau. Dùng ảnh PNG/JPEG/WebP hợp lệ, ảnh hỏng, tệp sai loại, tệp trên ngưỡng 5 MB và mẫu Markdown/bình luận chứa payload XSS (`<script>`, `javascript:`). | TR05–TR12, VI03, VI05, NG09 |
| Hiệu năng và trình duyệt | Quân chuẩn bị ≥1.000 bài và 20 người dùng đồng thời. Việt ghi số phiên bản thực tế của hai bản gần nhất cho mỗi trình duyệt Chrome, Firefox, Edge và kiểm tại 375, 768, 1440 px. | Q07, VI04 |

### 3. Thứ tự ưu tiên, trình tự thực hiện và bàn giao

**Phân cấp mức độ ưu tiên thực thi:**

| Mức ưu tiên | Nhóm phạm vi | Nguyên tắc chạy |
|---|---|---|
| **P0** (Ưu tiên cao nhất) | Bảo mật, xác thực/phân quyền (`BR-01/02/03/07`, `NFR-03/04`), chống XSS & upload an toàn (`NFR-05`), toàn vẹn/chống trùng/2 cấp (`BR-05/06/09`, `NFR-06`), health và backup/restore (`NFR-07/12`) | Chạy trước ngay sau khi nhận build T09; lỗi ở nhóm P0 chặn bàn giao cho tới khi được xử lý. |
| **P1** (Ưu tiên cao) | Các luồng nghiệp vụ chính (đọc/tìm/phân trang, vòng đời bài, Series, Tag, bỏ lưu/đọc lại, luồng UI lõi, responsive và bàn phím `NFR-02/08/09`) | Chạy ngay sau khi nhóm P0 ổn định; đảm bảo toàn bộ 11 US hoạt động đúng hành vi người dùng. |
| **P2** (Ưu tiên chuẩn) | Đo hiệu năng tải (`NFR-01`), kiểm tra log/audit (`NFR-11`) và đối chiếu tiêu chí bảo trì/CI/migration (`NFR-10`) | Chạy trên cùng commit đã ổn định sau P0/P1, dùng dữ liệu tải riêng để không làm lệch trạng thái ca chức năng. |

| Bước | Người phụ trách | Điều kiện và kết quả cần bàn giao |
|---|---|---|
| Duyệt kế hoạch và ca | Nguyên lập T01/T02. Quân duyệt T01, Trường review T02 | Dựa trên SRS, ADR-0001 và PA03 v1.1 đã nộp. Quân, Trường, Việt, Nguyên hoàn thiện T10–T13 theo đúng 40 mã ca đã thống nhất. |
| Chuẩn bị build | Quân chốt T09, Trường duyệt | Cần commit tích hợp, môi trường Compose có Nginx truy cập được, migration/seed, CI và kết quả smoke. Đối chiếu phiên bản trước khi ghi actual. |
| Chạy kiểm thử | Nguyên phụ trách API/tích hợp T14, Việt phụ trách UI/browser T15, Quân phụ trách hiệu năng/vận hành T16 | Chạy theo thứ tự `P0 → P1 → P2`. Các phép đo và restore dùng dữ liệu riêng để không làm đổi trạng thái của ca chức năng. |
| Sửa lỗi và kiểm lại | Trường điều phối T17, từng thành viên xử lý module phụ trách | Ghi mã lỗi, mức độ, ảnh hưởng, bước tái hiện và PR sửa. QA chạy lại ca lỗi và các ca hồi quy liên quan trên commit sửa. |
| Nghiệm thu | Nguyên tổng hợp T18, Quân duyệt kết quả và lỗi còn mở | Tổng hợp kết quả theo đúng mã T02 và đối chiếu các tiêu chí ở mục 4. |

**Phần Nguyên đang đợi.** T01 và T02 đã bám theo SRS, ADR-0001 (D01-01…D01-16) và báo cáo thiết kế PA03 v1.1 đã nộp. Hiện Nguyên đợi Quân duyệt T01 (mức ưu tiên, phân loại/ngưỡng lỗi và tiêu chí kết thúc) và Trường review độ bao phủ của T02. Sau khi chốt T01–T02, Quân, Trường, Việt và Nguyên sẽ hoàn thiện bốn bộ ca chi tiết T10–T13; khi chuyển sang thực thi, Nguyên đợi build T09 cùng T10–T13 đã duyệt.

### 4. Tiêu chí bắt đầu, phân loại lỗi và kết thúc

- **Bắt đầu thực thi (Entry Criteria):** Có build T09 được duyệt, môi trường Compose (có Nginx) chạy ổn định, seed tái lập được và bộ ca T10–T13 đã chốt. Nếu thiếu đầu vào, ghi rõ mã ca bị ảnh hưởng, người phụ trách và thông tin cần nhận.
- **Ghi nhận kết quả mỗi lần chạy:** Ghi mã ca, người chạy, thời gian, commit, môi trường, dữ liệu đầu, kết quả mong đợi, kết quả thực tế, trạng thái (`Đạt`, `Không đạt`, `Bị chặn`, `Chưa chạy`) và link minh chứng. Che/loại bỏ token và mật khẩu khỏi ảnh hoặc log bàn giao; giữ nguyên lần chạy ban đầu để truy vết sau khi sửa.
- **Phân loại mức độ lỗi (Severity) và quy tắc xử lý:**

| Mức độ lỗi | Tiêu chí tác động | Quy tắc xử lý và ảnh hưởng nghiệm thu |
|---|---|---|
| **Critical** (Nghiêm trọng) | Lộ Draft/ảnh Draft hoặc dữ liệu cá nhân, vượt quyền Owner/Admin, mất hoặc hỏng toàn vẹn DB, hệ thống không khởi động được hoặc gãy luồng chính. | **Bắt buộc sửa 100%** và kiểm thử lại đạt trước khi chốt PA04 (**0 lỗi Critical còn mở**). |
| **High** (Cao) | Sai quy tắc nghiệp vụ `BR-01…10`, sai mã HTTP/contract API, lỗ hổng XSS/upload sai lọt qua, sai điểm vote hoặc cho phép bình luận cấp 3. | **Bắt buộc sửa** và kiểm thử lại đạt; chỉ ngoại lệ khi có phê duyệt của Quân kèm đánh giá rủi ro rõ ràng. |
| **Medium** (Trung bình) | Lỗi UI/responsive nhẹ không chặn hoàn tất tác vụ, thông báo lỗi chưa rõ ràng, trạng thái loading/rỗng chưa nhất quán. | Ưu tiên sửa trước T18; nếu chưa kịp trước hạn nộp, ghi vào *Known Issues* kèm ảnh hưởng và hướng khắc phục để Quân duyệt. |
| **Low** (Thấp) | Sai lệch trình bày nhỏ, câu chữ hoặc căn lề không ảnh hưởng nghiệp vụ hay khả năng truy cập. | Ghi nhận để xử lý nếu còn thời gian hoặc đưa vào *Known Issues*. |

- **Tiêu chí kết thúc và đề nghị nghiệm thu (Exit Criteria):** Thực thi đủ **40/40 ca** đã duyệt có kết quả và minh chứng thật; **10/10 ca đặc tả sâu** có đủ `Context`, `Input`, `Expected Output`, `Steps`, `Actual Output`, `Result`; truy vết kết luận đầy đủ **11/11 US, 10/10 BR, 12/12 NFR**; **0 lỗi Critical** còn mở và mọi lỗi High đã xử lý hoặc có quyết định phê duyệt kèm đánh giá ảnh hưởng; lỗi đã sửa có bằng chứng kiểm thử lại (`retest`). Ca `Bị chặn` hoặc `Chưa chạy` tiếp tục nằm trong danh sách việc chưa hoàn tất, không thay thế kết quả kiểm thử.

## T02 · Danh mục ca kiểm thử và ma trận truy vết

### 1. Phân bổ và lựa chọn ca đặc tả sâu

| Bộ ca | Người soạn | Số ca | Ca đặc tả sâu | Nội dung cần quan sát |
|---|---|---:|---|---|
| T10 · Auth và vận hành | Nguyễn Đức Quân | 8 | Q03, Q06 | Phân quyền theo phiên và khả năng khôi phục đồng thời bài viết, ảnh |
| T11 · Nội dung và quản trị | Trần Nhật Trường | 12 | TR03, TR06, TR08 | Quyền đọc Draft, từ chối upload sai và toàn vẹn Series/Tag |
| T12 · Giao diện | Trần Lê Đức Việt | 8 | VI03, VI04 | Luồng xuất bản từ editor và khả năng hoàn tất tác vụ bằng bàn phím trên các kích thước màn hình |
| T13 · Tương tác | Trần Văn Nguyên | 12 | NG02, NG06, NG11 | Lưu trùng, đổi/hủy vote và từ chối bình luận cấp ba |
| **Tổng** | **4 thành viên** | **40** | **10 ca sâu** | |

### 2. Ma trận ca → yêu cầu

Dấu ★ chỉ ca được chọn đặc tả sâu. A và B là hai tài khoản thường, P là bài công khai dành cho ca. Toàn bộ các dòng dưới đây mô tả **kết quả mong đợi**. Trạng thái thực thi của 40 ca tại thời điểm lập báo cáo là **Chưa chạy**.

#### Nguyễn Đức Quân

| Mã ca | Ưu tiên | Tình huống và kết quả mong đợi | Yêu cầu liên quan |
|---|---|---|---|
| Q01 | P0 | Đăng ký tài khoản thường, thử email trùng sau chuẩn hóa và trường role ngoài quyền. User hợp lệ có role USER, email duy nhất, đường đăng ký không cấp Admin. | US-11 · BR-01 · NFR-04/06 |
| Q02 | P0 | Kiểm tra tài khoản test cùng mật khẩu và tài khoản `is_active=false`. Hash Argon2 có salt khác nhau, đăng nhập đúng thành công, sai mật khẩu hoặc tài khoản bị vô hiệu hóa nhận 401 chung, mật khẩu/hash không lộ qua API hoặc log. | US-11 · NFR-03/04/11 |
| Q03 ★ | P0 | Dùng phiên khách, JWT hết hạn, tài khoản `is_active=false`, User và Admin trên API hồ sơ/quản trị. Route bảo vệ trả 401 với khách/token hết hạn/inactive, 403 với User thiếu quyền. Tài khoản hợp lệ chỉ sửa được trường hồ sơ cho phép. | US-11/09 · BR-01 · NFR-04 |
| Q04 | P0 | Khởi động Compose (gồm Nginx) với migration và seed. Frontend truy cập được, health phản ánh DB sẵn sàng hoặc lỗi (200/503). Khởi động lại vẫn đọc được bài và ảnh trên volume. | US-01/07 · NFR-07 |
| Q05 | P2 | Đối chiếu log một request và một lần kiểm duyệt. Có method, path, status, thời gian, request ID, người kiểm duyệt, đối tượng, kết quả. Dữ liệu nhạy cảm được che. | US-09/11 · NFR-11 |
| Q06 ★ | P0 | Sao lưu PostgreSQL và uploads trước cập nhật, phục hồi sang môi trường test riêng. Đối chiếu bài, ảnh và quyền đọc trước/sau. | US-07/09/10 · NFR-12 |
| Q07 | P2 | Đo danh sách, chi tiết và tìm kiếm với ≥1.000 bài, 20 user đồng thời. Ghi số request từng luồng và tỷ lệ ≤2 giây, so ngưỡng ≥95%, loại thời gian tải ảnh và Internet ngoài phép đo. | US-01/02 · NFR-01 |
| Q08 | P2 | Đối chiếu commit bàn giao với phân lớp backend, migration Alembic, PR review, lint, CI và pytest Auth/Article/Vote. Kiểm số ca và phạm vi US theo SRS. | US-01…11 · NFR-10 |

#### Trần Nhật Trường

| Mã ca | Ưu tiên | Tình huống và kết quả mong đợi | Yêu cầu liên quan |
|---|---|---|---|
| TR01 | P1 | Guest mở feed và bài Published. Metadata, nội dung render và khối mã hiển thị đúng. Draft/hidden/deleted vắng trong feed và không đọc được qua URL công khai. | US-01 · BR-03/07 |
| TR02 | P1 | Tìm tiêu đề khác hoa/thường kết hợp Tag. Kết quả thỏa cả hai điều kiện, chỉ có bài public. Trang mặc định 10, tối đa 50, vượt số trang trả rỗng, kích thước 51 trả 422. | US-02 · BR-07 · NFR-02 |
| TR03 ★ | P0 | A tạo Draft có ảnh. A đọc được bài và ảnh. B/khách/Admin khác chủ nhận 404 khi đọc, feed/search không lộ metadata. | US-01/07 · BR-02/03/07 · NFR-04/05 |
| TR04 | P0 | A lưu Draft, xuất bản, đưa về Draft, xóa có xác nhận. Sau mỗi bước kiểm feed/detail. B không sửa/xóa được bài của A. | US-07 · BR-02/03/07 · NFR-04 |
| TR05 | P1 | Lưu bài với 5 Tag hợp lệ. Thử 6 Tag hoặc Tag không hợp lệ, lần ghi lỗi giữ nguyên bài và các liên kết cũ. | US-07 · BR-04 · NFR-06 |
| TR06 ★ | P0 | Upload sai loại, ảnh hỏng và ảnh vượt 5 MB. Đối chiếu mã 415/422/413 theo loại lỗi trong contract, kiểm dữ liệu sau từ chối. | US-06 · NFR-05 |
| TR07 | P1 | Upload PNG/JPEG/WebP hợp lệ, chèn vào Markdown rồi publish. Tên lưu do server cấp, ảnh đọc được đúng quyền trước/sau publish. | US-06/07 · NFR-04/05 |
| TR08 ★ | P0 | Tạo Series bằng bài Published của owner có Tag, sắp thứ tự, thử thêm bài của B. Kiểm rollback và điều hướng bài trước/sau. Khi có bài chuyển Draft, màn public và dữ liệu Tag không lộ bài riêng. | US-08/10 · BR-03/07/08 · NFR-04/06 |
| TR09 | P1 | Sửa thứ tự rồi xóa Series với xác nhận. Owner thao tác được, User khác bị từ chối, bài viết còn nguyên sau khi xóa chuỗi. | US-08 · BR-08 · NFR-04/06 |
| TR10 | P0 | Admin ẩn bài, owner đưa về Draft rồi publish lại. Bài vẫn hidden tới khi Admin unhide. Kiểm thêm yêu cầu xóa có xác nhận và xung đột revision. | US-09/07 · BR-02/07 · NFR-04/11 |
| TR11 | P1 | Tạo Tag, thử tạo/đổi tên Tag khác chỉ khác hoa thường và khoảng trắng. Bản trùng trả 409, dữ liệu cũ giữ nguyên. | US-10 · BR-10 · NFR-06 |
| TR12 | P1 | Xóa Tag đang dùng. Có cảnh báo theo phạm vi kiểm duyệt, yêu cầu xác nhận lại nếu số dùng đã đổi, xóa thành công chỉ gỡ liên kết và giữ bài. | US-10 · BR-07/10 · NFR-06 |

#### Trần Lê Đức Việt

| Mã ca | Ưu tiên | Tình huống và kết quả mong đợi | Yêu cầu liên quan |
|---|---|---|---|
| VI01 | P1 | Điền form đăng nhập/đăng ký sai rồi sửa. Lỗi cạnh trường, có label/focus, dữ liệu hợp lệ được giữ, đăng nhập đúng vào được trang cá nhân. | US-11 · NFR-09 |
| VI02 | P1 | Tìm/lọc trên UI, chuyển trang, thử không có kết quả và lỗi tải. Tham số, kết quả, trạng thái rỗng/lỗi khớp phản hồi API. | US-02 · BR-07 · NFR-02/09 |
| VI03 ★ | P1 | Tạo Draft bằng editor, xem preview, lưu, mở lại và publish. Nội dung/tag giữ đúng, bài chỉ xuất hiện công khai sau publish. | US-06/07 · BR-02/03/04/07 · NFR-09 |
| VI04 ★ | P1 | Kiểm luồng chính tại 375/768/1440 px trên hai phiên bản gần nhất của Chrome, Firefox, Edge. Ghi phiên bản thực tế. Kiểm tab/focus/đóng dialog, nội dung vừa màn hình, khối mã cuộn trong vùng riêng. | US-01/02/06/07/11 · NFR-08/09 |
| VI05 | P0 | Đối chiếu preview và trang đọc trên mẫu Markdown kiểm thử an toàn. Định dạng cho phép và syntax highlighting hiển thị, nội dung ngoài danh sách cho phép được xử lý nhất quán. | US-01/06 · NFR-05 |
| VI06 | P1 | A lưu và vote, tải lại, đổi sang B rồi đăng xuất. Nút lấy trạng thái từ ArticleDetail, hiển thị đúng người. Khách được dẫn tới đăng nhập khi thao tác. | US-03/04 · BR-05/09 · NFR-04 |
| VI07 | P1 | Thao tác Series bằng bàn phím. Thứ tự, focus, điều hướng bài trước/sau và thông báo khi lưu lỗi đều đúng. | US-08 · BR-08 · NFR-09 |
| VI08 | P1 | So sánh UI Admin và User. Thử ẩn bài, xác nhận xóa Tag và xử lý dữ liệu đã thay đổi. UI hiển thị đúng quyền, cảnh báo và phản hồi lỗi. | US-09/10 · BR-07/10 · NFR-04/09 |

#### Trần Văn Nguyên

| Mã ca | Ưu tiên | Tình huống và kết quả mong đợi | Yêu cầu liên quan |
|---|---|---|---|
| NG01 | P0 | A chưa lưu P. Gửi `saved=true`, nhận 200 và `saved=true`, danh sách bookmark của A thấy P. Thử `saved=true` vào bài Draft/hidden/deleted nhận 404. Guest gọi danh sách cá nhân nhận 401. | US-03 · BR-05/07 · NFR-04 |
| NG02 ★ | P0 | A lưu P hai lần và thử hai yêu cầu đồng thời từ trạng thái sạch. Cả hai lần trả trạng thái đã lưu, DB có đúng một cặp A/P. | US-03 · BR-05 · NFR-06 |
| NG03 | P1 | A đã lưu P. Bỏ lưu hai lần, cả hai trả 200 và `saved=false`. Thử lại với bài đã bị ẩn sau khi lưu: danh sách trả `article=null`, A vẫn bỏ lưu được. | US-03 · BR-05/07 · NFR-04/06 |
| NG04 | P1 | Seed A có 11 bookmark, B không có. A thấy 10 mục ở trang đầu, 1 mục ở trang sau, tổng 11. B thấy danh sách rỗng, không lộ mục của A khi đổi tài khoản. | US-03 · BR-05 · NFR-02/04 |
| NG05 | P0 | A chưa vote, P có điểm 0. Gửi `value=1`, nhận 200, `user_vote=1` và `vote_score=1`. Thử vote vào bài Draft/hidden/deleted nhận 404. Guest gửi vote nhận 401, điểm giữ nguyên. | US-04 · BR-05/07/09 · NFR-04 |
| NG06 ★ | P0 | A đặt +1, đổi sang -1 rồi hủy bằng 0. Điểm đi qua 1, -1, 0. Sau hủy DB không còn phiếu A/P. | US-04 · BR-05/09 · NFR-06 |
| NG07 | P1 | A gửi lại cùng `value=1`. Còn đúng một phiếu và điểm bằng 1. Gửi `value=2` nhận 422, điểm và phiếu cũ giữ nguyên. | US-04 · BR-05/09 · NFR-06 |
| NG08 | P1 | A +1, B -1 trên P. Đọc lại detail theo slug: tổng 0, `viewer_state.user_vote` lần lượt 1 và -1, Guest có `viewer_state=null`. | US-04 · BR-05/09 · NFR-04/06 |
| NG09 | P0 | A gửi bình luận gốc hợp lệ (kèm mẫu chứa `<script>`), nhận 201 và hiển thị dạng văn bản thuần an toàn. Nội dung chỉ gồm khoảng trắng hoặc dài 2.001 ký tự trả 422, form báo lỗi cạnh ô nhập và giữ nội dung đang soạn. Gửi vào bài Draft/hidden/deleted trả 404; Guest gửi nhận 401. | US-05 · BR-06/07 · NFR-04/05/09 |
| NG10 | P1 | B trả lời gốc của A trên P, nhận 201 và đúng ID cha. GET danh sách reply theo cha trả đúng luồng. Dùng cha từ bài khác trả 404. | US-05 · BR-06 · NFR-02/06 |
| NG11 ★ | P0 | Có gốc và một reply trên P. Thử trả lời reply, nhận 400. Đọc lại luồng và đối chiếu DB, không có bình luận cấp 3. | US-05 · BR-06 · NFR-06 |
| NG12 | P0 | A viết gốc trên bài của B, có reply. B xóa gốc nhận 403. A xóa gốc nhận 200 (logical delete `is_deleted=true`), ẩn nội dung/tác giả, giữ reply. Kiểm thêm xóa bình luận lá cũng dùng logical delete và quyền xóa của Admin. Trả lời gốc đã xóa nhận 400. | US-05 · BR-06 · NFR-04/06 |

### 3. Ma trận yêu cầu → ca kiểm thử

Trường có thể chọn một yêu cầu dưới đây để tìm các ca cần review. Q08 kiểm hồ sơ bảo trì và kiểm thử trên toàn bộ US. Mỗi US còn có ca chức năng riêng để quan sát hành vi của người dùng.

#### User Story

| Mã | Nội dung cần kiểm chứng | Ca liên quan |
|---|---|---|
| US-01 | Đọc bài công khai | Q04, Q07, Q08, TR01, TR03, VI04, VI05 |
| US-02 | Tìm kiếm và lọc theo Tag | Q07, Q08, TR02, VI02, VI04 |
| US-03 | Lưu bài cá nhân | Q08, VI06, NG01, NG02, NG03, NG04 |
| US-04 | Bình chọn bài viết | Q08, VI06, NG05, NG06, NG07, NG08 |
| US-05 | Bình luận hai cấp | Q08, NG09, NG10, NG11, NG12 |
| US-06 | Soạn Markdown, xem trước và tải ảnh | Q08, TR06, TR07, VI03, VI04, VI05 |
| US-07 | Vòng đời bài viết | Q04, Q06, Q08, TR03, TR04, TR05, TR07, TR10, VI03, VI04 |
| US-08 | Quản lý Series | Q08, TR08, TR09, VI07 |
| US-09 | Kiểm duyệt bài viết | Q03, Q05, Q06, Q08, TR10, VI08 |
| US-10 | Quản lý Tag | Q06, Q08, TR08, TR11, TR12, VI08 |
| US-11 | Tài khoản và phân quyền | Q01, Q02, Q03, Q05, Q08, VI01, VI04 |

#### Quy tắc nghiệp vụ

| Mã | Nội dung cần kiểm chứng | Ca liên quan |
|---|---|---|
| BR-01 | Quyền mặc định của tài khoản và cấp quyền Admin | Q01, Q03 |
| BR-02 | Chủ sở hữu sửa, xóa, đổi trạng thái bài | TR03, TR04, TR10, VI03 |
| BR-03 | Quyền đọc và tìm kiếm bản nháp | TR01, TR03, TR04, TR08, VI03 |
| BR-04 | Tối đa năm Tag mỗi bài | TR05, VI03 |
| BR-05 | Một vote và một bookmark cho mỗi cặp người–bài | VI06, NG01, NG02, NG03, NG04, NG05, NG06, NG07, NG08 |
| BR-06 | Bình luận tối đa hai cấp | NG09, NG10, NG11, NG12 |
| BR-07 | Điều kiện công khai bài viết | TR01, TR02, TR03, TR04, TR08, TR10, TR12, VI02, VI03, VI08, NG01, NG03, NG05, NG09 |
| BR-08 | Điều kiện thêm bài vào Series | TR08, TR09, VI07 |
| BR-09 | Điểm bằng tổng các phiếu | VI06, NG05, NG06, NG07, NG08 |
| BR-10 | Tên Tag duy nhất sau chuẩn hóa | TR11, TR12, VI08 |

#### Yêu cầu phi chức năng

| Mã | Nội dung cần kiểm chứng | Ca liên quan |
|---|---|---|
| NFR-01 | Hiệu năng tra cứu | Q07 |
| NFR-02 | Phân trang và giới hạn dữ liệu | TR02, VI02, NG04, NG10 |
| NFR-03 | Bảo mật mật khẩu | Q02 |
| NFR-04 | Xác thực và phân quyền | Q01, Q02, Q03, TR03, TR04, TR07, TR08, TR09, TR10, VI06, VI08, NG01, NG03, NG04, NG05, NG08, NG09, NG12 |
| NFR-05 | An toàn nội dung và upload | TR03, TR06, TR07, VI05, NG09 |
| NFR-06 | Toàn vẹn dữ liệu và giao dịch | Q01, TR05, TR08, TR09, TR11, TR12, NG02, NG03, NG06, NG07, NG08, NG10, NG11, NG12 |
| NFR-07 | Triển khai và khả dụng | Q04 |
| NFR-08 | Tương thích trình duyệt và responsive | VI04 |
| NFR-09 | Khả năng sử dụng và tiếp cận | VI01, VI02, VI03, VI04, VI07, VI08, NG09 |
| NFR-10 | Bảo trì và kiểm thử | Q08 |
| NFR-11 | Log và truy vết | Q02, Q05, TR10 |
| NFR-12 | Sao lưu và phục hồi | Q06 |

**Kết quả đối chiếu ở bước thiết kế:** 40 mã ca riêng biệt, 10 ca sâu. Cả 11/11 US, 10/10 BR và 12/12 NFR đều có ít nhất một ca liên kết. Khi review, Trường cần kiểm cả dữ liệu đầu, thao tác và kỳ vọng của từng liên kết. Kết quả đạt yêu cầu sản phẩm sẽ được ghi sau T14–T17.

## Tài liệu đối chiếu

- [SRS DevConnect, mục 3.2–3.3](DevConnect-AnalysisReport.md)
- [Quyết định baseline ADR-0001 (D01-01…D01-16)](adr/0001-pa03-baseline-decisions.md)
- [Thiết kế PA03 v1.1, mục 6–7](PA03-DesignReport.md)
- [Bảng phân công PA03/PA04, sheet PA04](../outputs/pa03-pa04-20261201/DevConnect_PhanCong_PA03_PA04.xlsx)
- *Lưu ý:* Bộ 12 ca chi tiết và 3 đặc tả sâu của nhóm tương tác (`T13`: `NG01–NG12`, đặc tả sâu `NG02`, `NG06`, `NG11`) sẽ được soạn thành tài liệu riêng theo mẫu PA04 sau khi chốt T01–T02.
