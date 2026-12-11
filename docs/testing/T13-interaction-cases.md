# T13 — Bộ ca kiểm thử Tương tác (`NG01`–`NG12`)

**Phạm vi:** Bookmark (`US-03`), Vote (`US-04`), Bình luận 2 cấp (`US-05`), `BR-05`, `BR-06`, `BR-09`, `NFR-02/04/05/06/09`.  
**Căn cứ:** SRS DevConnect, `ADR-0001` (`D01-03`, `D01-07`, `D01-08`), PA03 v1.1, `docs/PA04-BaoCao-T01-T02.md`.  
**Ca đặc tả sâu (3 ca):** `NG02`, `NG06`, `NG11`.  
**Lần chạy xác nhận cuối:** Commit sạch `3b119f7` (`git_dirty=false`, `code_diff_sha256=clean`, `source_tree_sha256=fc1047b88fbc`, `run_id=t14-20261211T150058Z-bcc093` cùng `NG09_UI` trong `t15-20261211T150450Z-e48cc9`). Dữ liệu lịch sử lưu tại `tasks/pa04-evidence/history/34fad12/` và `tasks/pa04-evidence/history/1269203-dirty/`.

---

## 1. Danh mục 12 ca kiểm thử

| Mã | Ưu tiên | Tên ca | Yêu cầu liên quan | Kết quả |
|---|---|---|---|---|
| **NG01** | P0 | Lưu bookmark hợp lệ, chặn lưu bài Draft/Hidden/Deleted và chặn Guest | US-03 · BR-05/07 · NFR-04 | Đạt |
| **NG02 ★** | P0 | Lưu bookmark trùng lặp tuần tự và đồng thời (concurrency + idempotent) | US-03 · BR-05 · NFR-06 | Đạt |
| **NG03** | P1 | Bỏ lưu bookmark idempotent và bỏ lưu bài đã bị ẩn (`article: null`) | US-03 · BR-05/07 · NFR-04/06 | Đạt |
| **NG04** | P1 | Phân trang danh sách bookmark cá nhân (11 mục) và cô lập dữ liệu giữa A và B | US-03 · BR-05 · NFR-02/04 | Đạt |
| **NG05** | P0 | Vote `+1` bài public, từ chối vote bài ẩn/nháp/xóa và từ chối Guest | US-04 · BR-05/07/09 · NFR-04 | Đạt |
| **NG06 ★** | P0 | Chuỗi chuyển vote `+1` → `-1` → `0` (hủy), kiểm tra điểm và xóa dòng DB | US-04 · BR-05/09 · NFR-06 | Đạt |
| **NG07** | P1 | Vote lặp cùng giá trị (idempotent) và từ chối giá trị ngoài `{-1, 0, 1}` (`422`) | US-04 · BR-05/09 · NFR-06 | Đạt |
| **NG08** | P1 | Cộng điểm đa người dùng (A `+1`, B `-1`) và `viewer_state` trên `ArticleDetail` | US-04 · BR-05/09 · NFR-04/06 | Đạt |
| **NG09** | P0 | Bình luận gốc hợp lệ, plain-text chống XSS, validation 1..2000 ký tự và giữ text UI | US-05 · BR-06/07 · NFR-04/05/09 | Đạt |
| **NG10** | P1 | Trả lời bình luận gốc (cấp 2), lọc theo cha và từ chối `parent_id` khác bài (`404`) | US-05 · BR-06 · NFR-02/06 | Đạt |
| **NG11 ★** | P0 | Từ chối bình luận cấp 3 (trả lời vào một câu trả lời cấp 2) với `400` | US-05 · BR-06 · NFR-06 | Đạt |
| **NG12** | P0 | Quyền xóa bình luận, logical delete `is_deleted=true`, giữ reply và chặn reply vào cha đã xóa | US-05 · BR-06 · NFR-04/06 | Đạt |

---

## 2. Tóm tắt các ca thường (`NG01`, `NG03`, `NG04`, `NG05`, `NG07`, `NG08`, `NG09`, `NG10`, `NG12`)

### NG01 — Lưu bookmark và kiểm tra điều kiện truy cập
- **Các bước:** A gửi `POST /api/v1/articles/{P.id}/bookmark` với `{"saved": true}`; thử bookmark bài Draft, Hidden, Deleted; Guest gọi `GET /api/v1/me/bookmarks`.
- **Kết quả mong đợi:** Bookmark bài P trả `200` (`saved=true`) và xuất hiện trong `GET /api/v1/me/bookmarks`. Bookmark bài Draft/Hidden/Deleted trả `404`. Guest nhận `401`.
- **Actual Output:** (`2026-12-11T15:00:55.729914+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `save=200`, `draft=404`, `hidden=404`, `deleted=404`, `guest=401`.
- **Result:** `Đạt`

### NG03 — Bỏ lưu bookmark idempotent và bài bị ẩn sau khi lưu
- **Các bước:** A đã lưu P, gửi `saved=false` hai lần; sau đó lưu bài khác rồi Admin ẩn bài đó, A gọi `GET /api/v1/me/bookmarks` và tiếp tục gửi `saved=false`.
- **Kết quả mong đợi:** Cả hai lần bỏ lưu đều trả `200` (`saved=false`). Khi bài bị ẩn, danh sách bookmark trả mục đó với `article: null` (không lộ metadata) và A vẫn bỏ lưu thành công `200`.
- **Actual Output:** (`2026-12-11T15:00:56.061267+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `unsave_twice=[200, 200]`, `hidden_article_is_null=true`, `unsave_hidden=200`.
- **Result:** `Đạt`

### NG04 — Phân trang bookmark (11 mục) và cô lập dữ liệu A/B
- **Các bước:** Seed A có 11 bookmark, B có 0 bookmark. A gọi `page=1&page_size=10` và `page=2&page_size=10`; B gọi `GET /api/v1/me/bookmarks`.
- **Kết quả mong đợi:** Trang 1 của A có 10 mục, trang 2 có 1 mục, `total_items=11`, `total_pages=2`. Danh sách của B rỗng `total_items=0`.
- **Actual Output:** (`2026-12-11T15:00:56.614804+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `p1_len=10`, `p2_len=1`, `total_a=11`, `total_b=0`.
- **Result:** `Đạt`

### NG05 — Vote `+1` hợp lệ và bảo vệ quyền
- **Các bước:** Trên bài P điểm 0, A gửi `{"value": 1}`; sau đó thử vote bài Draft/Hidden/Deleted; Guest gửi vote.
- **Kết quả mong đợi:** A nhận `200` (`user_vote=1`, `vote_score=1`); Draft/Hidden/Deleted trả `404`; Guest trả `401` và điểm không đổi.
- **Actual Output:** (`2026-12-11T15:00:56.664472+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `ok=200`, `draft=404`, `hidden=404`, `deleted=404`, `guest=401`.
- **Result:** `Đạt`

### NG07 — Vote lặp giá trị (idempotent) và từ chối giá trị ngoài phạm vi
- **Các bước:** A đang có vote `+1`, gửi lại `{"value": 1}`; sau đó gửi `{"value": 2}`.
- **Kết quả mong đợi:** Gửi lại `1` trả `200` (`user_vote=1`, `vote_score=1`), DB vẫn chỉ 1 dòng. Gửi `2` trả `422`, vote cũ và điểm số giữ nguyên.
- **Actual Output:** (`2026-12-11T15:00:56.877753+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `repeat_status=200`, `repeat_score=1`, `invalid_422=422`.
- **Result:** `Đạt`

### NG08 — Tổng hợp điểm đa người dùng và `viewer_state`
- **Các bước:** A vote `+1`, B vote `-1` trên bài P. Lần lượt gọi `GET /api/v1/articles/{P.slug}` dưới tư cách A, B và Guest.
- **Kết quả mong đợi:** `vote_score == 0`; `viewer_state.user_vote` tương ứng là `1` (A), `-1` (B), và `viewer_state: null` (Guest).
- **Actual Output:** (`2026-12-11T15:00:56.951708+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `score=0`, `a_vote=1`, `b_vote=-1`, `guest_state=null`.
- **Result:** `Đạt`

### NG09 — Bình luận gốc, chống XSS và giữ nội dung khi validation lỗi
- **Các bước:** A gửi bình luận chứa `<script>alert('xss')</script>`; thử gửi `"   "` và chuỗi 2.001 ký tự trên API và UI (`NG09_UI`); thử gửi vào Draft/Hidden/Deleted và phiên Guest.
- **Kết quả mong đợi:** Bình luận hợp lệ trả `201` và hiển thị như plain text an toàn; rỗng hoặc 2.001 ký tự trả `422` và UI giữ nguyên text đang nhập kèm lỗi cạnh ô; bài không public trả `404`; Guest trả `401`.
- **Actual Output:** (`2026-12-11T15:00:56.998111+00:00` API & `2026-12-11T15:06:13.682920+00:00` UI, commit `3b119f7`) API: `created=201`, `ws_422=422`, `long_422=422`, `draft_404=404`, `guest_401=401`. UI (`NG09_UI`): form bình luận hiển thị lỗi validation cạnh ô nhập và giữ nguyên nội dung `2.001` ký tự.
- **Result:** `Đạt`

### NG10 — Trả lời bình luận gốc (cấp 2) và từ chối cha khác bài
- **Các bước:** B trả lời bình luận gốc của A trên P (`parent_id=root.id`), gọi `GET /api/v1/articles/{P.id}/comments`; thử gửi reply với `parent_id` thuộc bài viết khác.
- **Kết quả mong đợi:** Reply trả `201` với đúng `parent_id`; GET trả đúng nhánh theo cha; `parent_id` khác bài trả `404`.
- **Actual Output:** (`2026-12-11T15:00:57.205031+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `reply_201=201`, `replies_count=1`, `cross_404=404`.
- **Result:** `Đạt`

### NG12 — Quyền xóa bình luận, logical delete và chặn reply cha đã xóa
- **Các bước:** A viết gốc trên bài của B, có 1 reply. B (chủ bài) thử `DELETE /api/v1/comments/{root.id}`; A xóa gốc; thử reply vào gốc đã xóa; kiểm tra thêm xóa reply lá và Admin xóa bình luận.
- **Kết quả mong đợi:** B nhận `403`. A xóa trả `200` (`is_deleted=true`), nội dung đổi thành `"Bình luận đã bị xóa"`, ẩn tác giả, reply con vẫn giữ nguyên. Reply vào gốc đã xóa trả `400`. Admin xóa thành công.
- **Actual Output:** (`2026-12-11T15:00:57.451410+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `article_owner_del_403=403`, `author_del_200=200`, `reply_deleted_parent_400=400`, `admin_del_leaf_200=200`.
- **Result:** `Đạt`

---

## 3. Đặc tả sâu (3 ca: `NG02`, `NG06`, `NG11`)

### NG02 ★ — Lưu bookmark trùng lặp tuần tự và đồng thời

- **Context:**
  - User A đã đăng nhập; bài công khai `P` chưa nằm trong danh sách bookmark của A.
  - Bảng `bookmarks` có ràng buộc `UNIQUE (user_id, article_id)` (`uq_bookmarks_user_article`).
- **Input:**
  - Hai yêu cầu `POST /api/v1/articles/{P.id}/bookmark` với body `{"saved": true}` gửi tuần tự, và 2 yêu cầu giống hệt nhau gửi đồng thời (concurrent threads/tasks) từ trạng thái sạch.
- **Expected Output:**
  - Cả hai request tuần tự và đồng thời đều trả HTTP `200 OK` (xử lý idempotent không sinh lỗi 500) với `{"article_id": P.id, "saved": true}`.
  - Truy vấn PostgreSQL `SELECT COUNT(*) FROM bookmarks WHERE user_id = A.id AND article_id = P.id` trả về đúng `1`.
- **Steps:**
  1. Đảm bảo DB chưa có bookmark `(A.id, P.id)`.
  2. Gửi `POST /api/v1/articles/{P.id}/bookmark` `{"saved": true}` lần 1 và lần 2 tuần tự.
  3. Xóa bookmark `(A.id, P.id)` về trạng thái sạch, sau đó phát đồng thời 2 request `POST /api/v1/articles/{P.id}/bookmark` `{"saved": true}` bằng ThreadPool.
  4. Đối chiếu response status, payload và truy vấn `psql` bảng `bookmarks`.
- **Actual Output:** (`2026-12-11T15:00:55.959408+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `seq=[200, 200]`, `concurrent=[200, 200]`, `db_count=1`. PostgreSQL chỉ lưu đúng 1 bản ghi duy nhất, không phát sinh lỗi `500` hay trùng lặp.
- **Result:** `Đạt`

### NG06 ★ — Chuỗi đổi và hủy Vote (`+1` → `-1` → `0`)

- **Context:**
  - User A chưa vote trên bài công khai `P` (`vote_score` khởi đầu bằng `0`).
- **Input:**
  - Lần 1: `POST /api/v1/articles/{P.id}/vote` `{"value": 1}`
  - Lần 2: `POST /api/v1/articles/{P.id}/vote` `{"value": -1}`
  - Lần 3: `POST /api/v1/articles/{P.id}/vote` `{"value": 0}`
- **Expected Output:**
  - Lần 1: `200 OK`, `user_vote = 1`, `vote_score = 1`; DB có 1 dòng `value = 1`.
  - Lần 2: `200 OK`, `user_vote = -1`, `vote_score = -1`; DB cập nhật cùng dòng đó thành `value = -1` (vẫn đúng 1 dòng).
  - Lần 3: `200 OK`, `user_vote = 0`, `vote_score = 0`; truy vấn DB `SELECT * FROM votes WHERE user_id = A.id AND article_id = P.id` trả `0` dòng (đã xóa khỏi bảng `votes`).
- **Steps:**
  1. Xác nhận bài P có `vote_score = 0` và chưa có dòng của A trong `votes`.
  2. Lần lượt gọi `POST /api/v1/articles/{P.id}/vote` với `value = 1`, `-1`, `0`.
  3. Sau mỗi bước kiểm tra JSON response, gọi `GET /api/v1/articles/{P.slug}` xác nhận `vote_score` & `viewer_state.user_vote`, và đối chiếu bảng `votes` trong PostgreSQL.
- **Actual Output:** (`2026-12-11T15:00:56.849977+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) Chuỗi `+1 -> -1 -> 0` trả `down_score=-1`, `cancel_score=0` và `db_rows_after=0` (đã xóa sạch dòng trong bảng `votes`).
- **Result:** `Đạt`

### NG11 ★ — Từ chối bình luận cấp 3 (`BR-06`)

- **Context:**
  - Bài công khai `P` đã có bình luận gốc `C1` (`parent_id = NULL`) và câu trả lời cấp 2 `C2` (`parent_id = C1.id`).
- **Input:**
  - User A gửi `POST /api/v1/articles/{P.id}/comments` với `{"content": "Thu tra loi cap 3", "parent_id": C2.id}`.
- **Expected Output:**
  - Backend từ chối với HTTP `400 Bad Request` (`error.code = "BUSINESS_RULE_VIOLATION"`).
  - Đọc lại `GET /api/v1/articles/{P.id}/comments` và truy vấn bảng `comments` trong PostgreSQL: không tồn tại bản ghi nào có `parent_id = C2.id` hay bình luận cấp 3.
- **Steps:**
  1. Tạo/kiểm tra tồn tại bình luận gốc `C1` và bình luận trả lời `C2` (`parent_id = C1.id`) trên bài `P`.
  2. Gửi `POST /api/v1/articles/{P.id}/comments` trỏ `parent_id = C2.id`.
  3. Kiểm tra HTTP status `400` và body lỗi chuẩn.
  4. Gọi `GET /api/v1/articles/{P.id}/comments` và truy vấn `psql` kiểm tra không có bản ghi mới được chèn.
- **Actual Output:** (`2026-12-11T15:00:57.374306+00:00`, commit `3b119f7`, `run_id=t14-20261211T150058Z-bcc093`) `level3_status=400` (`BUSINESS_RULE_VIOLATION`), `db_children_of_c2=0` trong bảng `comments`.
- **Result:** `Đạt`
