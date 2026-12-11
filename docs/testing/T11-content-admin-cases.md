# T11 — Bộ ca kiểm thử Nội dung và Quản trị (`TR01`–`TR12`)

**Phạm vi:** Đọc bài công khai, tìm kiếm/lọc Tag, phân trang, vòng đời bài viết (`DRAFT`/`PUBLISHED`/soft delete), upload ảnh & kiểm quyền đọc `/media/{uuid}`, Series và Admin Moderation/Tags (`US-01, 02, 06, 07, 08, 09, 10`).  
**Căn cứ:** SRS DevConnect, `ADR-0001`, PA03 v1.1 (30 operation, `media_assets`, `expected_updated_at`, xóa Tag 2 pha), `docs/PA04-BaoCao-T01-T02.md`.  
**Ca đặc tả sâu (3 ca):** `TR03`, `TR06`, `TR08`.  
**Lần chạy xác nhận cuối:** Commit sạch `3b119f7` (`git_dirty=false`, `code_diff_sha256=clean`, `source_tree_sha256=fc1047b88fbc`, `run_id=t14-20261211T150058Z-bcc093`). Dữ liệu lịch sử được lưu tại `tasks/pa04-evidence/history/34fad12/` và `tasks/pa04-evidence/history/1269203-dirty/`.

---

## 1. Danh mục 12 ca kiểm thử

| Mã | Ưu tiên | Tên ca | Yêu cầu liên quan | Kết quả |
|---|---|---|---|---|
| **TR01** | P1 | Guest đọc feed và bài `PUBLISHED`, kiểm tra ẩn `DRAFT`/`HIDDEN`/deleted | US-01 · BR-03/07 | Đạt |
| **TR02** | P1 | Tìm kiếm tiêu đề (không phân biệt hoa thường, escape wildcard) + Tag + phân trang `NFR-02` | US-02 · BR-07 · NFR-02 | Đạt |
| **TR03 ★** | P0 | Bảo mật Draft và ảnh thuộc Draft của A trước User B, Guest và Admin | US-01/07 · BR-02/03/07 · NFR-04/05 | Đạt |
| **TR04** | P0 | Vòng đời bài viết (Draft → Published → Draft → Soft Delete) và ownership | US-07 · BR-02/03/07 · NFR-04 | Đạt |
| **TR05** | P1 | Ràng buộc tối đa 5 Tag/bài và rollback transaction khi gửi 6 Tag hoặc Tag không tồn tại | US-07 · BR-04 · NFR-06 | Đạt |
| **TR06 ★** | P0 | Upload ảnh sai MIME/magic bytes, ảnh hỏng và ảnh vượt quá 5 MB (`415/422/413`) | US-06 · NFR-05 | Đạt |
| **TR07** | P1 | Upload PNG/JPEG/WebP hợp lệ, gán vào Markdown và kiểm quyền đọc trước/sau publish | US-06/07 · NFR-04/05 | Đạt |
| **TR08 ★** | P0 | Tạo Series, sắp thứ tự, từ chối bài của B, rollback lỗi và không lộ bài chuyển Draft | US-08/10 · BR-03/07/08 · NFR-04/06 | Đạt |
| **TR09** | P1 | Cập nhật thứ tự và xóa Series có xác nhận, bảo toàn bài viết | US-08 · BR-08 · NFR-04/06 | Đạt |
| **TR10** | P0 | Admin ẩn/bỏ ẩn/xóa bài, giữ trạng thái `is_hidden` khi owner sửa và chặn xung đột `409` | US-09/07 · BR-02/07 · NFR-04/11 | Đạt |
| **TR11** | P1 | Quản lý Tag: chuẩn hóa trim/lower và từ chối trùng tên `409 TAG_NAME_EXISTS` | US-10 · BR-10 · NFR-06 | Đạt |
| **TR12** | P1 | Xóa Tag 2 pha theo phạm vi kiểm duyệt (`409` xác nhận, bảo toàn bài viết) | US-10 · BR-07/10 · NFR-06 | Đạt |

---

## 2. Tóm tắt các ca thường (`TR01`, `TR02`, `TR04`, `TR05`, `TR07`, `TR09`, `TR10`, `TR11`, `TR12`)

### TR01 — Guest đọc feed và bài `PUBLISHED`, ẩn Draft/Hidden/Deleted
- **Các bước:** Guest gọi `GET /api/v1/articles` và `GET /api/v1/articles/{slug}` cho bài `PUBLISHED`, bài `DRAFT`, bài `is_hidden=true` và bài đã soft-delete.
- **Kết quả mong đợi:** Feed và bài `PUBLISHED` trả `200`, có `content_html` đã sanitize, `viewer_state: null`. Các bài `DRAFT`/`HIDDEN`/deleted vắng mặt hoàn toàn trên feed và trả `404 ARTICLE_NOT_FOUND` khi đọc trực tiếp.
- **Actual Output:** (`2026-12-11T15:00:53.300465+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `feed_count=4`, `pub_status=200`, `draft_guest=404`, `hidden_guest=404`, `deleted_guest=404`.
- **Result:** `Đạt`

### TR02 — Tìm kiếm tiêu đề kết hợp Tag và phân trang (`NFR-02`)
- **Các bước:** Gọi `GET /api/v1/articles` với `q` khác hoa/thường, ký tự wildcard `%` hoặc `_`, kết hợp `tag=<slug>`, `page_size=10`, trang vượt phạm vi, và `page_size=51`.
- **Kết quả mong đợi:** Chỉ trả bài public khớp đồng thời `q` và `tag`; wildcard `%`/`_` không khớp bừa bãi; trang mặc định 10, trang vượt phạm vi trả `200` với `data: []` và tổng thật; `page_size=51` trả `422`.
- **Actual Output:** (`2026-12-11T15:00:53.341706+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `search_total=1`, `wildcard_percent_total=0`, `oob_total=4` (`data: []`), `page_size_51=422`.
- **Result:** `Đạt`

### TR04 — Vòng đời bài viết và kiểm soát quyền sở hữu
- **Các bước:** A tạo `DRAFT`, xuất bản thành `PUBLISHED`, đưa về `DRAFT`, rồi xóa (`DELETE ?confirm=true`). Sau mỗi bước kiểm tra feed và detail. Thử dùng B và Admin gọi `PUT/DELETE` lên bài của A.
- **Kết quả mong đợi:** Sau xuất bản bài hiện công khai; đưa về Draft/xóa biến mất khỏi feed và URL công khai; B và Admin gọi `PUT/DELETE` nhận `403 FORBIDDEN`.
- **Actual Output:** (`2026-12-11T15:00:53.578485+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `pub=200`, `b_edit=403`, `unpub=200`, `del=200`.
- **Result:** `Đạt`

### TR05 — Giới hạn 5 Tag và toàn vẹn transaction
- **Các bước:** Lưu bài với 5 Tag hợp lệ, sau đó gửi `PUT /api/v1/articles/{id}` với 6 Tag và với Tag ID không tồn tại.
- **Kết quả mong đợi:** Lần 5 Tag thành công; lần 6 Tag và Tag không tồn tại trả `422`, giao dịch rollback giữ nguyên danh sách 5 Tag cũ trong DB.
- **Actual Output:** (`2026-12-11T15:00:53.643702+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `created=201`, `six_tags_status=422`, `remaining_tags=5`.
- **Result:** `Đạt`

### TR07 — Upload ảnh hợp lệ, chèn vào Markdown và kiểm quyền đọc
- **Các bước:** A upload ảnh PNG/JPEG/WebP hợp lệ -> gắn URL `/api/v1/media/{uuid}` vào bài Draft -> đọc ảnh bằng A và Guest -> xuất bản bài -> đọc ảnh bằng Guest.
- **Kết quả mong đợi:** Tên lưu trong DB là `storage_key` do server sinh; khi bài còn Draft chỉ A đọc được `200`, Guest nhận `404`; sau khi publish Guest đọc được `200` với `X-Content-Type-Options: nosniff`.
- **Actual Output:** (`2026-12-11T15:00:54.220755+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `png=201`, `jpg=201`, `webp=201`, `guest_before=404`, `guest_after=200` (header `nosniff` hợp lệ).
- **Result:** `Đạt`

### TR09 — Cập nhật thứ tự và xóa Series có xác nhận
- **Các bước:** A tạo Series 2 bài, đảo vị trí qua `PUT /api/v1/series/{id}`, User B thử `PUT/DELETE` Series của A, A gọi `DELETE /api/v1/series/{id}?confirm=true`.
- **Kết quả mong đợi:** Đổi vị trí thành công; B bị từ chối `403`; sau khi A xóa Series, bản ghi Series và `series_articles` bị xóa nhưng 2 bài viết vẫn còn nguyên và đọc công khai bình thường.
- **Actual Output:** (`2026-12-11T15:00:54.887480+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) Trên fixture `series_id=7` (`series_slug="series-tr08-150052"`), bài `published_article_id=3446` (`tr07-150052`) và bài `draft_article_id=3445` (`tr05-150052`): `b_put_status=403`, `b_delete_status=403`, `a_delete_status=200`; sau khi xóa Series: `series_guest_after_delete_status=404`, `series_owner_after_delete_status=404`, `series_db_rows_after_delete=0`, `series_articles_db_rows_after_delete=0`; cả 2 bài vẫn tồn tại nguyên trạng (`published_article_guest_status=200`, `published_article_state="PUBLISHED"`, `draft_article_guest_status=404`, `draft_article_owner_status=200`, `draft_article_state="DRAFT"`). Minh chứng từng phép kiểm tra lưu trong `tasks/pa04-evidence/t14/results.json`.
- **Result:** `Đạt`

### TR10 — Admin kiểm duyệt bài và xung đột revision `409`
- **Các bước:** Admin gọi `GET /api/v1/admin/articles` kiểm tra không có Draft; ẩn bài (`action=hide`, có `reason` và `expected_updated_at`); A đưa bài về Draft rồi publish lại; Admin gọi lại `hide` với `expected_updated_at` cũ; Admin `unhide` rồi `delete` có `confirm_delete=true`.
- **Kết quả mong đợi:** Khi A chuyển Draft→Published bài vẫn `is_hidden=true` cho tới khi Admin `unhide`; `expected_updated_at` cũ trả `409 ARTICLE_STATE_CHANGED`; xóa đặt `deleted_at` và bài mất khỏi public.
- **Actual Output:** (`2026-12-11T15:00:54.979590+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `hide=200`, `stale_409=409`, `still_hidden=true`, `unhide=200`, `delete=200`.
- **Result:** `Đạt`

### TR11 — Tạo/sửa Tag chuẩn hóa trim/lower (`BR-10`)
- **Các bước:** Admin tạo Tag `"FastAPI Test"`, sau đó tạo Tag `"  fastApi test  "` và thử đổi tên Tag khác thành `"FASTAPI TEST"`.
- **Kết quả mong đợi:** Các bản trùng sau `trim().lower()` đều trả `409 TAG_NAME_EXISTS`, dữ liệu DB không tạo bản trùng.
- **Actual Output:** (`2026-12-11T15:00:55.012885+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `create=201`, `dup_409=409` (`TAG_NAME_EXISTS`).
- **Result:** `Đạt`

### TR12 — Xóa Tag 2 pha theo phạm vi kiểm duyệt
- **Các bước:** Gắn Tag T cho 1 bài `PUBLISHED` và 1 bài `DRAFT`. Admin gọi `DELETE /api/v1/admin/tags/{id}` không `confirm`; sau đó gửi `confirm=true&expected_usage=<sai>` và cuối cùng `confirm=true&expected_usage=1`.
- **Kết quả mong đợi:** Chưa confirm trả `409 TAG_DELETE_CONFIRMATION_REQUIRED` với `usage_count=1` (không đếm Draft); sai `expected_usage` trả `409 TAG_USAGE_CHANGED`; đúng `expected_usage=1` trả `200`, xóa Tag và `article_tags`, giữ nguyên 2 bài viết.
- **Actual Output:** (`2026-12-11T15:00:55.101768+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `phase1_usage=1`, `wrong_409=409`, `delete_200=200`.
- **Result:** `Đạt`

---

## 3. Đặc tả sâu (3 ca: `TR03`, `TR06`, `TR08`)

### TR03 ★ — Bảo mật Draft và ảnh thuộc Draft của A trước B, Khách và Admin

- **Context:**
  - Hệ thống chạy qua Nginx; User A, User B (`role=USER`) và Admin (`role=ADMIN`) đã tồn tại.
  - A upload một ảnh PNG hợp lệ (`/api/v1/media/{uuid}`) và tạo một bài viết `DRAFT` (title `"Bi mat Draft A"`, `cover_image_url` và nội dung Markdown chứa `/api/v1/media/{uuid}`).
- **Input:**
  - Yêu cầu đọc chi tiết bài `GET /api/v1/articles/{slug_draft}` và đọc ảnh `GET /api/v1/media/{uuid}` từ 4 danh tính: User A (owner), User B, Guest (không token), Admin.
  - Yêu cầu tìm kiếm `GET /api/v1/articles?q=Bi+mat+Draft` từ Guest/B và `GET /api/v1/admin/articles` từ Admin.
- **Expected Output:**
  - User A đọc cả bài viết và ảnh trả `200 OK` (`Cache-Control: private, no-store`).
  - Guest, User B và **Admin** gọi `GET /api/v1/articles/{slug_draft}` đều nhận `404 ARTICLE_NOT_FOUND` giống nhau (không lộ title/author/slug).
  - Guest, User B và **Admin** gọi `GET /api/v1/media/{uuid}` đều nhận `404`.
  - Feed/Search công khai và danh sách kiểm duyệt `GET /api/v1/admin/articles` hoàn toàn không chứa bài Draft của A.
- **Steps:**
  1. Đăng nhập User A, upload ảnh PNG và `POST /api/v1/articles` với `status="DRAFT"` gắn ảnh vừa upload.
  2. Dùng token A gọi `GET /api/v1/articles/{slug_draft}` và `GET /api/v1/media/{uuid}`.
  3. Gọi 2 URL trên với phiên Guest, token User B và token Admin.
  4. Gọi `GET /api/v1/articles?q=Bi+mat+Draft` và `GET /api/v1/admin/articles` (bằng token Admin) để kiểm tra rò rỉ metadata.
- **Actual Output:** (`2026-12-11T15:00:53.511206+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `owner_art=200`, `owner_img=200`, `guest_art=404`, `guest_img=404`, `userb_art=404`, `userb_img=404`, `admin_art=404`, `admin_img=404`, `search_leaked=0`, `admin_list_has_draft=false`. Minh chứng tại `tasks/pa04-evidence/t14/results.json`.
- **Result:** `Đạt`

### TR06 ★ — Từ chối upload tệp sai loại, ảnh hỏng và ảnh vượt 5 MB

- **Context:**
  - User A đã đăng nhập với JWT hợp lệ. Endpoint kiểm thử là `POST /api/v1/uploads/images` đi qua Nginx (`client_max_body_size 10m` để FastAPI xử lý kiểm ngưỡng 5 MB).
- **Input:**
  1. Tệp văn bản đổi đuôi `.png` gửi kèm `Content-Type: text/plain` hoặc `image/svg+xml`.
  2. Tệp đổi tên `.png` có `Content-Type: image/png` nhưng nội dung bytes không giải mã được thành ảnh (ảnh hỏng / PNG có CRC corrupt hoặc bytes text).
  3. Tệp PNG hợp lệ có kích thước `5.242.881` bytes (`5 MB + 1 byte`).
- **Expected Output:**
  - Tệp sai MIME/extension (`text/plain` / `image/svg+xml`) trả `415 IMAGE_TYPE_UNSUPPORTED`.
  - Tệp ảnh hỏng/giả nội dung PNG trả `422 IMAGE_INVALID`.
  - Tệp `5.242.881` bytes trả `413 FILE_TOO_LARGE`.
  - Đối chiếu PostgreSQL (`media_assets`) và thư mục `/app/uploads`: không có bản ghi hay tệp rác lưu lại sau các request bị từ chối.
- **Steps:**
  1. Đếm số bản ghi `media_assets` và số tệp trong `/app/uploads` trước khi chạy.
  2. Gửi `POST /api/v1/uploads/images` với 3 loại input sai trên.
  3. Ghi nhận HTTP status code và JSON error envelope (`code`, `message`).
  4. Kiểm tra lại số bản ghi `media_assets` và tệp trong `/app/uploads`.
- **Actual Output:** (`2026-12-11T15:00:54.116091+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`, sau khi sửa `BUG-03`) `mime_415=415`, `corrupt_422=422`, `oversize_413=413`, `db_delta=0` (không sinh bản ghi rác trong bảng `media_assets` và không lưu tệp rác).
- **Result:** `Đạt`

### TR08 ★ — Tạo Series, toàn vẹn sở hữu, rollback và che bài chuyển Draft

- **Context:**
  - User A có 2 bài `PUBLISHED` (`P1`, `P2`, có gắn Tag) và 1 bài `DRAFT`; User B có 1 bài `PUBLISHED` (`PB`).
- **Input:**
  1. A tạo Series (`POST /api/v1/series`) chứa `[P1.id, P2.id]`.
  2. A thử cập nhật Series (`PUT /api/v1/series/{id}`) kèm bài `PB.id` của B, rồi thử kèm bài `DRAFT` mới.
  3. A sắp xếp lại `[P2.id, P1.id]` rồi chuyển `P1` về `DRAFT`.
- **Expected Output:**
  - Tạo Series thành công `201`, `GET /api/v1/series/{slug}` trả `[P1, P2]` kèm `navigation` (`P1.next_slug == P2.slug`, `P2.previous_slug == P1.slug`).
  - Thử thêm `PB.id` của B trả `403 SERIES_ARTICLE_FORBIDDEN`; thử thêm Draft mới trả `422 SERIES_ARTICLE_INVALID`; giao dịch rollback giữ nguyên danh sách cũ trong DB.
  - Sau đảo vị trí `[P2, P1]`, điều hướng công khai cập nhật đúng (`P2 -> P1`).
  - Khi `P1` chuyển về `DRAFT`: owner xem `GET /api/v1/series/{slug}` vẫn thấy `P1` trong `memberships` với `state="DRAFT"`, nhưng màn public (`articles`, `navigation`, `article_count`) và `GET /api/v1/articles?tag=...` hoàn toàn không lộ `P1`.
- **Steps:**
  1. Đăng nhập A tạo Series với `[P1.id, P2.id]` và kiểm tra `GET /api/v1/series/{slug}`.
  2. Gửi `PUT /api/v1/series/{id}` chứa `[P1.id, PB.id]`, kiểm tra mã lỗi `403` và trạng thái DB không đổi.
  3. Gửi `PUT /api/v1/series/{id}` với `[P2.id, P1.id]`, kiểm tra thứ tự và navigation.
  4. A chuyển `P1` về `DRAFT` (`PUT /api/v1/articles/{P1.id}`), sau đó gọi `GET /api/v1/series/{slug}` dưới tư cách Guest và Owner A, đồng thời gọi `GET /api/v1/articles?tag=...`.
- **Actual Output:** (`2026-12-11T15:00:54.500937+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `create=201`, `add_b=403`, khi chuyển `P1` về `DRAFT` thì `public_count=1` (Guest chỉ thấy `P2`), trong khi `owner_members=2` (vẫn giữ membership để chỉnh sửa). Minh chứng tại `tasks/pa04-evidence/t14/results.json`.
- **Result:** `Đạt`
