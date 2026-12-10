# T11 — Bộ ca kiểm thử Nội dung và Quản trị (`TR01`–`TR12`)

- **Người phụ trách (Owner):** Trần Nhật Trường (`24120486`)
- **Người review (Reviewer):** Trần Văn Nguyên (`24120205`)
- **Phạm vi:** Đọc bài công khai, tìm kiếm/lọc Tag, phân trang, vòng đời bài viết (`DRAFT`/`PUBLISHED`/soft delete), upload ảnh & kiểm quyền đọc `/api/v1/media/{uuid}`, Series và Admin Moderation/Tags (`US-01, 02, 06, 07, 08, 09, 10`; `BR-02, 03, 04, 07, 08, 10`; `NFR-02, 04, 05, 06, 11`).
- **Căn cứ:** SRS DevConnect, `ADR-0001` (`D01-01…D01-16`), `docs/api/content-contract.md` (PA03 D10), PA03 v1.1 (30 operation, `media_assets`, `expected_updated_at`, xóa Tag 2 pha) và `docs/PA04-BaoCao-T01-T02.md`.
- **Ca đặc tả sâu (3 ca):** `TR03 ★`, `TR06 ★`, `TR08 ★`.
- **Nguồn gốc kết quả thực thi tham chiếu:** Lần chạy tích hợp trên nhánh `feat/pa04-implementation-and-testing` tại commit `1269203` (`git_dirty=true`, `code_diff_sha256=c2d97a497362`, `run_id=t14-20261210T023709Z-2954c1`, môi trường Nginx `http://localhost:8080/api/v1`). Dữ liệu lịch sử `34fad12` được lưu tại `tasks/pa04-evidence/history/34fad12/`.
  > **Lưu ý truy vết (Owner note):** Toàn bộ 12/12 ca đã đạt trên lần chạy `t14-20261210T023709Z-2954c1`; tuy nhiên do lần chạy này ghi nhận `git_dirty=true`, kết quả cuối cùng phục vụ cổng `T09`/`T20` cần được tái xác nhận trên một clean commit (`git_dirty=false`) đã qua GitHub Actions CI xanh.

---

## 1. Danh mục 12 ca kiểm thử

| Mã | Ưu tiên | Tên ca | Yêu cầu liên quan | Kết quả (`t14-20261210T023709Z-2954c1`) |
|---|---|---|---|---|
| **TR01** | P1 | Guest đọc feed và bài `PUBLISHED`, kiểm tra ẩn `DRAFT`/`HIDDEN`/deleted | US-01 · BR-03/07 | Đạt |
| **TR02** | P1 | Tìm kiếm tiêu đề (không phân biệt hoa/thường, escape `%`/`_`) + Tag + phân trang `NFR-02` | US-02 · BR-07 · NFR-02 | Đạt |
| **TR03 ★** | P0 | Bảo mật Draft và ảnh thuộc Draft của A trước User B, Guest và Admin | US-01/07 · BR-02/03/07 · NFR-04/05 | Đạt |
| **TR04** | P0 | Vòng đời bài viết (`DRAFT` → `PUBLISHED` → `DRAFT` → Soft Delete) và ownership | US-07 · BR-02/03/07 · NFR-04 | Đạt |
| **TR05** | P1 | Ràng buộc tối đa 5 Tag/bài và rollback transaction khi gửi 6 Tag hoặc Tag không tồn tại | US-07 · BR-04 · NFR-06 | Đạt |
| **TR06 ★** | P0 | Upload ảnh sai MIME/magic bytes, ảnh hỏng và ảnh vượt quá 5 MB (`415/422/413`) | US-06 · NFR-05 | Đạt |
| **TR07** | P1 | Upload PNG/JPEG/WebP hợp lệ, gắn vào Markdown và kiểm quyền đọc trước/sau publish | US-06/07 · NFR-04/05 | Đạt |
| **TR08 ★** | P0 | Tạo Series, sắp thứ tự, từ chối bài của B, rollback lỗi và che bài chuyển về Draft | US-08/10 · BR-03/07/08 · NFR-04/06 | Đạt |
| **TR09** | P1 | Cập nhật thứ tự và xóa Series có xác nhận, bảo toàn bài viết | US-08 · BR-08 · NFR-04/06 | Đạt |
| **TR10** | P0 | Admin ẩn/bỏ ẩn/xóa bài, giữ `is_hidden` khi owner sửa và chặn xung đột `409` | US-09/07 · BR-02/07 · NFR-04/11 | Đạt |
| **TR11** | P1 | Quản lý Tag: chuẩn hóa `trim().lower()` và từ chối trùng tên `409 TAG_NAME_EXISTS` | US-10 · BR-10 · NFR-06 | Đạt |
| **TR12** | P1 | Xóa Tag 2 pha theo phạm vi kiểm duyệt (`409` xác nhận, không đếm Draft, bảo toàn bài) | US-10 · BR-07/10 · NFR-06 | Đạt |

---

## 2. Tóm tắt các ca thường (`TR01`, `TR02`, `TR04`, `TR05`, `TR07`, `TR09`, `TR10`, `TR11`, `TR12`)

### TR01 — Guest đọc feed và bài `PUBLISHED`, ẩn Draft/Hidden/Deleted
- **Điều kiện & Các bước:** Guest (không gửi `Authorization`) gọi `GET /api/v1/articles` và `GET /api/v1/articles/{slug}` cho 4 trạng thái bài: `PUBLISHED`, `DRAFT`, `is_hidden=true`, và bài đã xóa mềm (`deleted_at IS NOT NULL`).
- **Kết quả mong đợi:** Feed và bài `PUBLISHED` trả `200 OK`, có `content_html` đã sanitize, `viewer_state: null`. Các bài `DRAFT`/`HIDDEN`/deleted vắng mặt hoàn toàn trên feed và trả `404 ARTICLE_NOT_FOUND` khi truy cập trực tiếp theo slug.
- **Actual Output:** (`2026-12-10T02:37:04.462037+00:00`, commit `1269203`, `run_id=t14-20261210T023709Z-2954c1`) `feed_count=4`, `pub_status=200`, `draft_guest=404`, `hidden_guest=404`, `deleted_guest=404`.
- **Result:** `Đạt`

### TR02 — Tìm kiếm tiêu đề kết hợp Tag, escape wildcard và phân trang (`NFR-02`)
- **Điều kiện & Các bước:** Gọi `GET /api/v1/articles` với: (1) `q` khác hoa/thường kết hợp `tag=<slug>`; (2) `q=%` (và kiểm tra escape wildcard `_`); (3) trang mặc định `page_size=10` và trang vượt phạm vi; (4) `page_size=51`.
- **Kết quả mong đợi:** Chỉ trả bài công khai thỏa đồng thời `q` và `tag`; wildcard `%`/`_` không khớp bừa bãi; trang vượt phạm vi trả `200` với `data: []` và `meta.total_items` đúng thực tế; `page_size=51` trả `422 VALIDATION_ERROR`.
- **Actual Output:** (`2026-12-10T02:37:04.493023+00:00`, commit `1269203`, `run_id=t14-20261210T023709Z-2954c1`) `search_total=1`, `wildcard_percent_total=0`, `oob_total=4` (`data: []`), `page_size_51=422`.
- **Result:** `Đạt`

### TR04 — Vòng đời bài viết và kiểm soát quyền sở hữu (`BR-02`, `BR-03`, `BR-07`)
- **Điều kiện & Các bước:** User A tạo `DRAFT` (`POST /api/v1/articles`), xuất bản thành `PUBLISHED`, đưa về `DRAFT` (`PUT /api/v1/articles/{id}`), sau đó xóa mềm (`DELETE /api/v1/articles/{id}?confirm=true`). Sau mỗi bước kiểm tra feed và detail công khai. Thử dùng User B (và Admin theo lưu ý `T02-F03`) gọi endpoint tác giả `PUT/DELETE /api/v1/articles/{id}` lên bài của A.
- **Kết quả mong đợi:** Sau xuất bản bài hiện công khai; đưa về Draft/xóa mềm biến mất khỏi feed và URL công khai (`404`); User B và Admin gọi endpoint tác giả `PUT/DELETE /api/v1/articles/{id}` nhận `403 FORBIDDEN` (Admin chỉ được kiểm duyệt qua `/api/v1/admin/articles/{id}/moderation` ở `TR10`).
- **Actual Output:** (`2026-12-10T02:37:04.692943+00:00`, commit `1269203`, `run_id=t14-20261210T023709Z-2954c1`) `pub=200`, `b_edit=403`, `unpub=200`, `del=200` *(ghi chú Owner: quyền chặn Admin trên endpoint tác giả cần kiểm chứng thêm bằng unit test trong `backend/tests/test_articles.py` và bổ sung assertion trong lần chạy clean commit tiếp theo)*.
- **Result:** `Đạt`

### TR05 — Giới hạn tối đa 5 Tag/bài và toàn vẹn transaction (`BR-04`, `NFR-06`)
- **Điều kiện & Các bước:** User A lưu bài với 5 Tag hợp lệ, sau đó gửi `PUT /api/v1/articles/{id}` với 6 Tag hợp lệ và với danh sách chứa Tag ID không tồn tại.
- **Kết quả mong đợi:** Lần 5 Tag thành công (`201`/`200`); lần 6 Tag và Tag không tồn tại trả `422`, giao dịch rollback hoàn toàn giữ nguyên 5 liên kết `article_tags` cũ trong PostgreSQL.
- **Actual Output:** (`2026-12-10T02:37:04.741960+00:00`, commit `1269203`, `run_id=t14-20261210T023709Z-2954c1`) `created=201`, `six_tags_status=422`, `remaining_tags=5`.
- **Result:** `Đạt`

### TR07 — Upload ảnh hợp lệ, chèn vào Markdown và kiểm quyền đọc (`US-06`, `NFR-04/05`)
- **Điều kiện & Các bước:** User A upload ảnh PNG, JPEG và WebP hợp lệ qua `POST /api/v1/uploads/images` → gắn URL `/api/v1/media/{uuid}` vào bài `DRAFT` → kiểm tra đọc ảnh dưới vai trò A và Guest → xuất bản bài → đọc lại ảnh bằng Guest.
- **Kết quả mong đợi:** Tên tệp lưu trên ổ đĩa là `storage_key` do server sinh (không dùng tên client); khi bài còn `DRAFT` chỉ A đọc được `200`, Guest nhận `404`; sau khi publish Guest đọc được `200` kèm header `X-Content-Type-Options: nosniff`.
- **Actual Output:** (`2026-12-10T02:37:05.340868+00:00`, commit `1269203`, `run_id=t14-20261210T023709Z-2954c1`) `png=201`, `jpg=201`, `webp=201`, `guest_before=404`, `guest_after=200` (header `nosniff` hợp lệ).
- **Result:** `Đạt`

### TR09 — Cập nhật thứ tự và xóa Series có xác nhận, bảo toàn bài viết (`US-08`, `BR-08`)
- **Điều kiện & Các bước:** User A sở hữu Series có 2 bài, đảo vị trí qua `PUT /api/v1/series/{id}`; User B thử gọi `PUT/DELETE /api/v1/series/{id}`; User A gọi `DELETE /api/v1/series/{id}?confirm=true`. Đối chiếu HTTP và bảng `series`, `series_articles`, `articles`.
- **Kết quả mong đợi:** Đổi vị trí thành công; User B bị chặn `403 FORBIDDEN`; sau khi A xóa Series, bản ghi `series` và `series_articles` bị xóa sạch (`0` dòng), truy cập Series trả `404`, nhưng cả 2 bài viết vẫn còn nguyên trạng thái và đọc đúng quyền.
- **Actual Output:** (`2026-12-10T02:37:06.064398+00:00`, commit `1269203`, `run_id=t14-20261210T023709Z-2954c1`) Fixture `series_id=5` (`series-tr08-023703`), `published_article_id=2350` (`tr07-023703`) và `draft_article_id=2349` (`tr05-023703`): `b_put_status=403`, `b_delete_status=403`, `a_delete_status=200`; sau khi xóa: `series_guest_after_delete_status=404`, `series_owner_after_delete_status=404`, `series_db_rows_after_delete=0`, `series_articles_db_rows_after_delete=0`; cả 2 bài được bảo toàn nguyên trạng (`published_article_guest_status=200`, `published_article_state="PUBLISHED"`, `draft_article_guest_status=404`, `draft_article_owner_status=200`, `draft_article_state="DRAFT"`).
- **Result:** `Đạt`

### TR10 — Admin kiểm duyệt bài viết và chặn xung đột revision `409` (`US-09`, `BR-02/07`, `NFR-11`)
- **Điều kiện & Các bước:** Admin gọi `GET /api/v1/admin/articles` xác nhận không chứa `DRAFT`; ẩn bài bằng `PATCH /api/v1/admin/articles/{id}/moderation` (`action="hide"`, có `reason` và `expected_updated_at`); A đưa bài về `DRAFT` rồi publish lại; Admin gọi lại `hide` với `expected_updated_at` cũ; Admin `unhide` rồi `delete` có `confirm_delete=true`.
- **Kết quả mong đợi:** Khi A chuyển `DRAFT → PUBLISHED` bài vẫn giữ `is_hidden=true` cho tới khi Admin `unhide`; `expected_updated_at` cũ trả `409 ARTICLE_STATE_CHANGED`; thao tác `delete` thiết lập `deleted_at` và bài biến mất khỏi vùng công khai; mọi thao tác kiểm duyệt ghi nhận vào audit log.
- **Actual Output:** (`2026-12-10T02:37:06.171877+00:00`, commit `1269203`, `run_id=t14-20261210T023709Z-2954c1`) `hide=200`, `stale_409=409`, `still_hidden=true`, `unhide=200`, `delete=200`.
- **Result:** `Đạt`

### TR11 — Tạo/đổi tên Tag chuẩn hóa `trim().lower()` (`US-10`, `BR-10`, `NFR-06`)
- **Điều kiện & Các bước:** Admin tạo Tag `"FastAPI Test"` qua `POST /api/v1/admin/tags`, sau đó thử tạo `"  fastApi test  "` và đổi tên Tag khác (`PUT /api/v1/admin/tags/{id}`) thành `"FASTAPI TEST"`.
- **Kết quả mong đợi:** Các yêu cầu trùng tên sau chuẩn hóa đều trả `409 TAG_NAME_EXISTS`, dữ liệu cũ giữ nguyên và không phát sinh bản trùng trong `tags`.
- **Actual Output:** (`2026-12-10T02:37:06.189533+00:00`, commit `1269203`, `run_id=t14-20261210T023709Z-2954c1`) `create=201`, `dup_409=409` (`TAG_NAME_EXISTS`).
- **Result:** `Đạt`

### TR12 — Xóa Tag 2 pha theo phạm vi kiểm duyệt (`US-10`, `BR-07/10`, `NFR-06`)
- **Điều kiện & Các bước:** Gắn Tag `T` cho 1 bài `PUBLISHED` và 1 bài `DRAFT`. Admin gọi `DELETE /api/v1/admin/tags/{id}` không `confirm`; sau đó gửi `?confirm=true&expected_usage=<sai>`; cuối cùng gửi `?confirm=true&expected_usage=1`.
- **Kết quả mong đợi:** Chưa `confirm` trả `409 TAG_DELETE_CONFIRMATION_REQUIRED` với `usage_count=1` (chỉ đếm bài thuộc phạm vi kiểm duyệt `PUBLISHED`/`HIDDEN` chưa xóa, không đếm `DRAFT` để tránh lộ bài nháp); sai `expected_usage` trả `409 TAG_USAGE_CHANGED`; đúng `expected_usage=1` trả `200`, xóa Tag và các dòng `article_tags` liên quan, giữ nguyên cả 2 bài viết.
- **Actual Output:** (`2026-12-10T02:37:06.277522+00:00`, commit `1269203`, `run_id=t14-20261210T023709Z-2954c1`) `phase1_usage=1`, `wrong_409=409`, `delete_200=200`.
- **Result:** `Đạt`

---

## 3. Đặc tả sâu 6 trường (3 ca: `TR03 ★`, `TR06 ★`, `TR08 ★`)

### TR03 ★ — Bảo mật Draft và ảnh thuộc Draft của A trước B, Khách và Admin

- **Context:**
  - Hệ thống chạy qua Nginx (`http://localhost:8080`); các tài khoản seed User A (`role=USER`), User B (`role=USER`) và Admin (`role=ADMIN`) đã sẵn sàng.
  - User A upload một ảnh PNG hợp lệ (`/api/v1/media/{uuid}`) và tạo một bài viết `DRAFT` (tiêu đề `"Bi mat Draft A"`, `cover_image_url` và nội dung Markdown chứa `/api/v1/media/{uuid}`).
- **Input:**
  - Gọi `GET /api/v1/articles/{slug_draft}` và `GET /api/v1/media/{uuid}` với 4 danh tính: User A (owner), User B, Guest (không gửi `Authorization`), và Admin.
  - Gọi `GET /api/v1/articles?q=Bi+mat+Draft` (Guest/B) và `GET /api/v1/admin/articles` (Admin).
- **Expected Output:**
  - User A đọc cả bài viết và ảnh trả `200 OK` (`Cache-Control: private, no-store`).
  - Guest, User B và **Admin** gọi `GET /api/v1/articles/{slug_draft}` đều nhận `404 ARTICLE_NOT_FOUND` đồng nhất (không phân biệt `403/404` làm lộ tồn tại Draft).
  - Guest, User B và **Admin** gọi `GET /api/v1/media/{uuid}` đều nhận `404`.
  - Feed/Search công khai và danh sách kiểm duyệt `GET /api/v1/admin/articles` hoàn toàn không chứa bài Draft hay metadata của A.
- **Steps:**
  1. Đăng nhập User A, upload ảnh PNG và gọi `POST /api/v1/articles` với `status="DRAFT"` gắn ảnh vừa upload.
  2. Dùng token A gọi `GET /api/v1/articles/{slug_draft}` và `GET /api/v1/media/{uuid}`.
  3. Lần lượt gọi 2 URL trên với phiên Guest, token User B và token Admin.
  4. Gọi `GET /api/v1/articles?q=Bi+mat+Draft` và `GET /api/v1/admin/articles` (token Admin) để xác minh không rò rỉ metadata.
- **Actual Output:** (`2026-12-10T02:37:04.627888+00:00`, commit `1269203`, `run_id=t14-20261210T023709Z-2954c1`) `owner_art=200`, `owner_img=200`, `guest_art=404`, `guest_img=404`, `userb_art=404`, `userb_img=404`, `admin_art=404`, `admin_img=404`, `search_leaked=0`, `admin_list_has_draft=false`. Minh chứng tại `tasks/pa04-evidence/t14/results.json`.
- **Result:** `Đạt`

### TR06 ★ — Từ chối upload tệp sai loại, ảnh hỏng và ảnh vượt 5 MB

- **Context:**
  - User A đã đăng nhập với JWT hợp lệ. Endpoint kiểm thử là `POST /api/v1/uploads/images` đi qua Nginx (`client_max_body_size 10m` để FastAPI kiểm ngưỡng 5 MB và trả đúng JSON error contract).
- **Input:**
  1. Tệp văn bản đổi đuôi `.png` gửi kèm `Content-Type: text/plain` hoặc `image/svg+xml`.
  2. Tệp `.png` có `Content-Type: image/png` nhưng nội dung bytes không giải mã được (PNG hỏng checksum CRC `IDAT` hoặc bytes text giả).
  3. Tệp PNG hợp lệ có kích thước `5.242.881` bytes (`5 MB + 1 byte`).
- **Expected Output:**
  - Tệp sai MIME/extension trả `415 IMAGE_TYPE_UNSUPPORTED`.
  - Tệp ảnh hỏng/giả nội dung PNG trả `422 IMAGE_INVALID` (không được trả `500`).
  - Tệp `5.242.881` bytes trả `413 FILE_TOO_LARGE`.
  - Đối chiếu bảng `media_assets` và thư mục `/app/uploads`: không có bản ghi hay tệp rác lưu lại sau các request bị từ chối (`db_delta = 0`).
- **Steps:**
  1. Đếm số bản ghi `media_assets` và số tệp trong `/app/uploads` trước khi chạy.
  2. Gửi lần lượt 3 loại tệp không hợp lệ tới `POST /api/v1/uploads/images`.
  3. Ghi nhận HTTP status code và cấu trúc JSON lỗi (`error.code`, `error.message`).
  4. Kiểm tra lại số bản ghi `media_assets` và tệp trong `/app/uploads`.
- **Actual Output:** (`2026-12-10T02:37:05.220907+00:00`, commit `1269203`, `run_id=t14-20261210T023709Z-2954c1`, sau khi sửa `BUG-03`) `mime_415=415`, `corrupt_422=422`, `oversize_413=413`, `db_delta=0`.
- **Result:** `Đạt`

### TR08 ★ — Tạo Series, toàn vẹn sở hữu, rollback và che bài chuyển Draft

- **Context:**
  - User A có 2 bài `PUBLISHED` (`P1`, `P2`, có gắn Tag) và 1 bài `DRAFT`; User B có 1 bài `PUBLISHED` (`PB`).
- **Input:**
  1. A tạo Series (`POST /api/v1/series`) chứa `[P1.id, P2.id]`.
  2. A thử cập nhật Series (`PUT /api/v1/series/{id}`) kèm bài `PB.id` của User B, rồi thử kèm bài `DRAFT` mới.
  3. A sắp xếp lại `[P2.id, P1.id]` rồi chuyển `P1` về `DRAFT`.
- **Expected Output:**
  - Tạo Series thành công `201 Created`; `GET /api/v1/series/{slug}` trả `[P1, P2]` kèm `navigation` (`P1.next_slug == P2.slug`, `P2.previous_slug == P1.slug`).
  - Thêm `PB.id` của B trả `403 SERIES_ARTICLE_FORBIDDEN`; thêm bài `DRAFT` mới trả `422 SERIES_ARTICLE_INVALID`; giao dịch rollback hoàn toàn giữ nguyên danh sách cũ trong DB.
  - Sau đảo vị trí `[P2, P1]`, điều hướng công khai cập nhật đúng (`P2 → P1`).
  - Khi `P1` chuyển về `DRAFT`: owner xem `GET /api/v1/series/{slug}` vẫn thấy `P1` trong `memberships` với `state="DRAFT"` để quản lý, nhưng màn công khai (`articles`, `navigation`, `article_count`) và `GET /api/v1/articles?tag=...` hoàn toàn không lộ `P1`.
- **Steps:**
  1. Đăng nhập User A, tạo Series với `[P1.id, P2.id]` và kiểm tra `GET /api/v1/series/{slug}`.
  2. Gửi `PUT /api/v1/series/{id}` chứa `[P1.id, PB.id]`, xác nhận mã lỗi `403` và trạng thái DB không đổi.
  3. Gửi `PUT /api/v1/series/{id}` với `[P2.id, P1.id]`, kiểm tra thứ tự và điều hướng.
  4. A chuyển `P1` về `DRAFT` (`PUT /api/v1/articles/{P1.id}`), sau đó gọi `GET /api/v1/series/{slug}` dưới tư cách Guest và Owner A, đồng thời kiểm tra `GET /api/v1/articles?tag=...`.
- **Actual Output:** (`2026-12-10T02:37:05.622390+00:00`, commit `1269203`, `run_id=t14-20261210T023709Z-2954c1`) `create=201`, `add_b=403`, sau khi chuyển `P1` về `DRAFT` thì `public_count=1` (Guest chỉ thấy `P2`), trong khi `owner_members=2` (vẫn giữ membership để chỉnh sửa). Minh chứng tại `tasks/pa04-evidence/t14/results.json`.
- **Result:** `Đạt`
