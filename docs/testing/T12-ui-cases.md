# T12 — Bộ ca kiểm thử Giao diện và An toàn Nội dung (`VI01`–`VI08`)

**Phạm vi:** Giao diện Next.js 16 (Auth forms, Search/Filter, ByteMD/Markdown Editor, Reader, Interactions UI, Series UI, Admin UI), responsive `375 / 768 / 1440 px`, khả năng tiếp cận bàn phím/focus (`NFR-09`), tương thích trình duyệt (`NFR-08`) và sanitize chống XSS (`NFR-05`).  
**Căn cứ:** SRS DevConnect, `docs/design/D08-ui-flow.md`, PA03 v1.1, `docs/PA04-BaoCao-T01-T02.md`.  
**Ca đặc tả sâu (2 ca):** `VI03`, `VI04`.  
**Lần chạy xác nhận cuối:** Commit sạch `3b119f7` (`git_dirty=false`, `code_diff_sha256=clean`, `source_tree_sha256=fc1047b88fbc`, `run_id=t15-20261211T150450Z-e48cc9`). Dữ liệu lịch sử được lưu tại `tasks/pa04-evidence/history/34fad12/` và `tasks/pa04-evidence/history/1269203-dirty/`.

---

## 1. Danh mục 8 ca kiểm thử

| Mã | Ưu tiên | Tên ca | Yêu cầu liên quan | Kết quả |
|---|---|---|---|---|
| **VI01** | P1 | Form đăng nhập/đăng ký: label, focus, báo lỗi cạnh trường, giữ dữ liệu hợp lệ | US-11 · NFR-09 | Đạt |
| **VI02** | P1 | Giao diện tìm kiếm, lọc Tag, phân trang, trạng thái rỗng và lỗi tải | US-02 · BR-07 · NFR-02/09 | Đạt |
| **VI03 ★** | P1 | Luồng tác giả tạo Draft bằng Editor, live preview, giữ bản nháp, mở lại và xuất bản | US-06/07 · BR-02/03/04/07 · NFR-09 | Đạt |
| **VI04 ★** | P1 | Kiểm thử đa trình duyệt, responsive `375 / 768 / 1440 px`, bàn phím và focus trap | US-01/02/06/07/11 · NFR-08/09 | Bị chặn |
| **VI05** | P0 | An toàn render Markdown/HTML (GFM + syntax highlight + chống XSS ở preview và trang đọc) | US-01/06 · NFR-05 | Đạt |
| **VI06** | P1 | Đồng bộ trạng thái Vote & Bookmark từ `ArticleDetail`, đổi tài khoản và điều hướng Guest | US-03/04 · BR-05/09 · NFR-04 | Đạt |
| **VI07** | P1 | Thao tác quản lý Series bằng bàn phím, điều hướng Bài trước/Bài sau và xử lý lỗi lưu | US-08 · BR-08 · NFR-09 | Đạt |
| **VI08** | P1 | Phân biệt giao diện User vs Admin, kiểm duyệt bài, xóa Tag 2 pha và xung đột `409` | US-09/10 · BR-07/10 · NFR-04/09 | Đạt |

---

## 2. Tóm tắt các ca thường (`VI01`, `VI02`, `VI05`, `VI06`, `VI07`, `VI08`)

### VI01 — Form đăng nhập và đăng ký (`NFR-09`)
- **Các bước:** Mở `/register` và `/login`, nhập sai định dạng email/mật khẩu ngắn, sửa lại rồi đăng nhập đúng.
- **Kết quả mong đợi:** Mọi input có `<label>`, `aria-invalid="true"` và thông báo lỗi đặt cạnh trường liên quan, dữ liệu hợp lệ được giữ lại, đăng nhập thành công chuyển đúng vào `/me` hoặc `?next=` nội bộ hợp lệ.
- **Actual Output:** (`2026-12-11T15:04:56.005242+00:00`, commit `3b119f7`, `run_id=t15-20261211T150450Z-e48cc9`) `aria_invalid="true"`, giá trị hợp lệ `preserved_user="valid_u"` được giữ nguyên khi báo lỗi cạnh trường, đăng nhập thành công chuyển về `/me`. Minh chứng tại `tasks/pa04-evidence/t15/results.json`.
- **Result:** `Đạt`

### VI02 — Tìm kiếm, lọc Tag, phân trang, trạng thái rỗng và lỗi
- **Các bước:** Trên `/search`, nhập từ khóa `"FastAPI"`, kiểm tra cập nhật URL & kết quả, sau đó nhập từ khóa không tồn tại `"ZZZ_NO_MATCH_999"` và kiểm tra trạng thái rỗng kèm nút `Xóa bộ lọc`.
- **Kết quả mong đợi:** URL cập nhật `q`, `tag`, `page`; đổi bộ lọc reset `page=1`; khi không có bài hiện trạng thái rỗng `Không tìm thấy bài viết phù hợp` kèm nút `Xóa bộ lọc`; khi lỗi hiện nút `Thử lại`.
- **Actual Output:** (`2026-12-11T15:05:03.131278+00:00`, commit `3b119f7`, `run_id=t15-20261211T150450Z-e48cc9`) URL `/search?q=FastAPI&page=1` trả `matched=10` bài; chuyển trang 2 (`?q=FastAPI&page=2`), đổi bộ lọc Tag reset về `?q=FastAPI&tag=fastapi&page=1`; bộ chọn `56` Tag tải thêm (`tag_load_more_visible=true`), tìm kiếm và giữ nguyên Tag khi mô phỏng lỗi + `Thử lại` (`selected_preserved_on_tag_error=true`); tìm không khớp hiện `EmptyState` (`empty_state_visible=true`); và regression `BUG-04` trễ phản hồi 800 ms giữ nguyên `bug04_retained_input="BUG04_KEEP_TYPING"`.
- **Result:** `Đạt`

### VI05 — An toàn Markdown/HTML và Syntax Highlighting (`NFR-05`)
- **Các bước:** Nhập Markdown chứa tiêu đề, bảng GFM, code block và payload XSS (`<script>`, `<img onerror=...>`, `javascript:`) vào Editor preview và trang đọc bài.
- **Kết quả mong đợi:** GFM và syntax highlighting hiển thị đúng; không có script nào thực thi, thẻ `<script>`, thuộc tính `onerror` và URL `javascript:` bị loại bỏ đồng nhất ở cả preview và trang chi tiết.
- **Actual Output:** (`2026-12-11T15:05:12.182037+00:00`, commit `3b119f7`, `run_id=t15-20261211T150450Z-e48cc9`) Cả ByteMD live preview và trang đọc (`/articles/ui-bytemd-editor-test-1797001504`) đều render `<table>` (`preview_table_count=1`, `reader_table_count=1`), code block `highlight.js` có `7` span `hljs-*` với màu cú pháp khác màu chữ nền (`preview_syntax_color_differs=true`, `reader_syntax_color_differs=true`), `preview_xss=0`, `reader_xss=0` (`0` thẻ `<script>`/`<iframe>`, `0` thuộc tính `on*`, `0` URL `javascript:`/`vbscript:`/`data:`), đồng thời `scripts/test_frontend_sanitize.mjs --browser` xác nhận `ssr_browser_equivalence_passed=true` trên `16/16` ca.
- **Result:** `Đạt`

### VI06 — Đồng bộ Vote & Bookmark và chuyển tài khoản
- **Các bước:** User A đăng nhập, upvote + bookmark bài P -> reload trang -> đăng xuất -> Guest bấm nút Vote/Bookmark.
- **Kết quả mong đợi:** Sau reload User A thấy đúng nút đang active từ `viewer_state`; đăng xuất xóa sạch trạng thái người xem trước; Guest bấm Vote/Bookmark chuyển tới `/login?next=/articles/...`.
- **Actual Output:** (`2026-12-11T15:06:11.884987+00:00`, commit `3b119f7`, `run_id=t15-20261211T150450Z-e48cc9`) Vote & Bookmark khôi phục chính xác sau reload, xóa sạch khi đăng xuất và điều hướng Guest tới `/login?next=...`.
- **Result:** `Đạt`

### VI07 — Quản lý Series bằng bàn phím và điều hướng
- **Các bước:** Mở `/dashboard/series/[id]`, dùng bàn phím (`Tab`, nút di chuyển lên/xuống) đổi vị trí 2 bài, lưu rồi mở `/series/[slug]` và `/articles/[slug]`.
- **Kết quả mong đợi:** Sắp xếp được hoàn toàn bằng bàn phím, nút `Bài trước` ở bài đầu và `Bài sau` ở bài cuối ở trạng thái `disabled`.
- **Actual Output:** (`2026-12-11T15:06:17.407774+00:00`, commit `3b119f7`, `run_id=t15-20261211T150450Z-e48cc9`) Sắp xếp Series bằng bàn phím thành công (`prev_disabled=true`), đồng thời trên `55` bài xuất bản bổ sung (`58` bài khả dụng), tải thêm trang (`series_pool_has_load_more=true`), tìm kiếm và mô phỏng lỗi + `Thử lại` giữ nguyên thứ tự Series đang sửa (`members_kept_on_error=true`).
- **Result:** `Đạt`

### VI08 — Giao diện Admin Moderation và Tag 2 pha
- **Các bước:** User thường vào `/admin/articles` -> kiểm tra màn `403`. Admin vào `/admin/articles` và `/admin/tags` tạo Tag trùng tên để kiểm tra lỗi inline `409`.
- **Kết quả mong đợi:** User thường bị chặn `403`; Admin truy cập được bảng kiểm duyệt và thấy thông báo lỗi inline chính xác.
- **Actual Output:** (`2026-12-11T15:06:21.203895+00:00`, commit `3b119f7`, `run_id=t15-20261211T150450Z-e48cc9`) User thường nhận màn `403`; Admin truy cập `/admin/articles` (chụp ảnh `ui-admin-articles-1440.png`) và nhận thông báo inline `409`: `dup_msg="Tên Tag đã tồn tại (không phân biệt hoa/thường)."`.
- **Result:** `Đạt`

---

## 3. Đặc tả sâu (2 ca: `VI03`, `VI04`)

### VI03 ★ — Tạo Draft bằng Editor, preview, lưu, mở lại và xuất bản

- **Context:**
  - User A đã đăng nhập trên trình duyệt kết nối tới `http://localhost:8080`.
  - Danh mục Tag hệ thống có sẵn ít nhất 6 Tag.
- **Input:**
  - Tiêu đề bài thử nghiệm UI, tóm tắt, nội dung Markdown có code block và ảnh upload PNG hợp lệ (`test-upload.png`), chọn 2 Tag (và kiểm thử ràng buộc tối đa 5 Tag).
- **Expected Output:**
  - Trình soạn thảo cho xem trước trực tiếp (live preview), upload ảnh thành công và chèn URL `/api/v1/media/{uuid}` vào Markdown.
  - Bộ chọn Tag khóa hoặc báo lỗi khi thử chọn Tag thứ 6 (`BR-04`).
  - Lưu `DRAFT`: bài hiển thị trong `/dashboard/articles`, Guest mở `/search` không thấy bài.
  - Mở lại từ Dashboard (`/editor/[id]`): tiêu đề, Markdown, ảnh và Tag giữ nguyên.
  - Bấm `Xuất bản`: chuyển hướng sang `/articles/[slug]`, Guest đọc được bài công khai.
- **Steps:**
  1. Đăng nhập User A, mở `/editor/new`.
  2. Nhập tiêu đề, tóm tắt, Markdown có code block + payload test XSS (`VI05`); upload ảnh PNG và quan sát live preview.
  3. Kiểm tra giới hạn tối đa 5 Tag, giữ lại số Tag hợp lệ.
  4. Nhấn `Lưu nháp`, kiểm tra Dashboard và kiểm tra feed công khai không lộ bài.
  5. Mở lại bài từ `/editor/[id]`, xác nhận dữ liệu giữ nguyên, nhấn `Xuất bản` và kiểm tra hiển thị công khai.
- **Actual Output:** (`2026-12-11T15:05:12.181982+00:00`, commit `3b119f7`, `run_id=t15-20261211T150450Z-e48cc9`) Dùng ByteMD Editor với bộ chọn `56` Tag (`initial_tag_count=50`, nút `Tải thêm Tag` và tìm kiếm khả dụng), kiểm tra nút Tag thứ 6 bị khóa (`sixth_tag_disabled=true` theo `BR-04`), giữ 2 Tag `["Docker", "FastAPI"]`, lưu nháp, xác nhận Guest không thấy, mở lại `/editor/[id]` xác nhận giữ nguyên tiêu đề, Markdown, ảnh (`reopened_image_loaded=true`) và 2 Tag, xuất bản sang `/articles/ui-bytemd-editor-test-1797001504` (`published_slug="ui-bytemd-editor-test-1797001504"`) và xác nhận Guest đọc được bài cùng ảnh đính kèm (`guest_image_loaded=true`).
- **Result:** `Đạt`

### VI04 ★ — Responsive `375 / 768 / 1440 px`, bàn phím và đa trình duyệt (`NFR-08`, `NFR-09`)

- **Context:**
  - Build T09 chạy qua Nginx; dữ liệu có bài viết chứa khối mã nguồn dài (`> 100` ký tự mỗi dòng).
  - Kiểm tra trên 3 trình duyệt thực tế: Chromium `159.0.8154.6`, Firefox `159.0`, Microsoft Edge `158.0.4370.61`.
- **Input:**
  - Các màn hình: Trang chủ (`/`), Tìm kiếm (`/search`), Chi tiết bài (`/articles/[slug]`), Đăng nhập (`/login`), Editor (`/editor/new`), Dashboard (`/dashboard/articles`).
  - 3 kích thước viewport: `375×812` (Mobile), `768×1024` (Tablet), `1440×900` (Desktop).
- **Expected Output:**
  - Ở cả 3 kích thước trên cả 3 trình duyệt, `document.documentElement.scrollWidth <= window.innerWidth` (không tràn ngang trang).
  - Khối `<pre><code>` dài cuộn ngang độc lập mà không làm vỡ khung trang.
  - Điều hướng bàn phím `Tab` đi tuần tự, nhấn `Esc` đóng được Dialog xác nhận và trả focus đúng.
  - Không có `page_errors` trên các trình duyệt kiểm thử.
- **Steps:**
  1. Mở đủ 6 màn hình (`/`, `/search`, `/articles/kien-truc-3-tang-voi-fastapi-va-postgresql-15`, `/login`, `/editor/new`, `/dashboard/articles`) trên Chromium `159.0.8154.6`, Firefox `159.0` và Edge `158.0.4370.61` ở `1440×900`, `768×1024`, `375×812`, xác nhận trang tải thành công (`HTTP < 400`) trước khi đo `scrollWidth` vs `innerWidth` (`checks_count=54`).
  2. Tại `375×812` trên trang chi tiết bài viết, kiểm tra khối `<pre>` cuộn ngang độc lập (`pre.scrollWidth > pre.clientWidth`, `pre.scrollLeft` tăng khi cuộn).
  3. Mở Dialog xác nhận trên `/dashboard/articles` bằng bàn phím, kiểm tra vòng `Tab` và `Shift+Tab` trong dialog, nhấn `Esc` đóng dialog và xác nhận focus trả về đúng nút mở.
  4. Chụp lại 7 ảnh minh chứng tại `375`, `768`, `1440` (`ui-home-*.png`, `ui-article-*.png`, `ui-admin-articles-1440.png`) lưu tại `tasks/pa04-evidence/t15/`.
- **Actual Output:** (`2026-12-11T15:06:07.820563+00:00`, commit `3b119f7`, `run_id=t15-20261211T150450Z-e48cc9`)
  - Đã chạy và đạt toàn bộ `54` phép đo (`6` trang × `3` viewport × `3` trình duyệt sẵn có: `chromium 159.0.8154.6`, `firefox 159.0`, `msedge 158.0.4370.61`) với `0` tràn ngang, `code_scroll_375_verified=true`, `dialog_tab_wrap=true`, `dialog_shift_tab_wrap=true`, `dialog_esc_focus_return=true`, `page_errors=[]`.
  - Tổ hợp bị chặn theo `NFR-08` & ngoại lệ ghi nhận: host chỉ cài sẵn 1 phiên bản hiện hành cho mỗi trình duyệt, thiếu 3 phiên bản `N-1` (`Chrome N-1`, `Firefox N-1`, `Edge N-1`). Tác động đánh giá ở mức thấp nhưng chưa có phê duyệt ngoại lệ chính thức (`exception_approval=Pending`).
- **Result:** `Bị chặn` *(toàn bộ phép đo đã thực thi trên bản hiện hành của Chromium/Firefox/Edge đều đạt; còn thiếu 3 phiên bản `N-1` theo `NFR-08`)*.
