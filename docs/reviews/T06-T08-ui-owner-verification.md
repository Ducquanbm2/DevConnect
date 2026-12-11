# Báo cáo Kiểm toán & Xác nhận Owner `T06` & `T08` — Giao diện Frontend (Auth, Article, ByteMD Editor, Series & Admin)

- **Người phụ trách (Owner `T06`, `T08`):** Trần Lê Đức Việt (`24120245`, GitHub `dviet193`)
- **Người review (Reviewer):** Trần Văn Nguyên (`24120205`, GitHub `vannguyn`)
- **Ngày rà soát:** 11/12/2026
- **Phạm vi:** `US-01`, `US-02`, `US-03`, `US-04`, `US-05`, `US-06`, `US-07`, `US-08`, `US-09`, `US-10`, `US-11`; `BR-01`–`BR-10`; `NFR-02`, `NFR-04`, `NFR-05`, `NFR-08`, `NFR-09`.
- **Nguồn mã nguồn được kiểm toán:** Nhánh tích hợp PA04 `origin/feat/pa04-implementation-and-testing` (`432a80c`, PR `#20`, bao gồm bản triển khai `1269203`, `code_diff_sha256: c2d97a497362`), đối chiếu với thiết kế D08 ([`D08-ui-flow.md`](../design/D08-ui-flow.md)), `ADR-0001` và `PA03-DesignReport.md` trên `origin/develop` (`bf0e874`).
- **Ghi chú an toàn Gitflow:** Toàn bộ mã nguồn Frontend trong `frontend/src/` đã được Trần Văn Nguyên tích hợp đồng bộ cùng Backend/Nginx/Tests trên nhánh PR `#20`. Để tránh xung đột với 141 tệp của PR `#20` và giữ nguyên trạng thái sạch trên `develop`, Owner không sao chép hay sửa đè code sang nhánh khác; tài liệu này ghi nhận kết quả kiểm toán trực tiếp từng màn hình và thành phần Frontend của `T06`/`T08` trên commit `432a80c`.

---

## 1. Đối chiếu Tác vụ `T06` — UI Auth, Đọc/Tìm bài, Hồ sơ & Trình soạn thảo ByteMD

| Nhóm màn hình (`D08`) | Tệp mã nguồn đã kiểm toán (`frontend/src/`) | Quy tắc & thiết kế đối chiếu | Kết quả kiểm toán |
|---|---|---|---|
| **UI-04 / UI-05 · Đăng nhập & Đăng ký** (`/login`, `/register`) | `app/login/page.tsx`, `app/register/page.tsx`, `features/auth/AuthContext.tsx` | `sanitizeNextPath` chỉ chấp nhận đường dẫn nội bộ bắt đầu bằng `/` (chặn `//` và `\\` chống open redirect); form có `<label>`, `aria-invalid`, `aria-describedby`; `EMAIL_EXISTS`/`USERNAME_EXISTS` hiển thị cạnh trường và giữ nguyên dữ liệu đã nhập; **không có trường chọn `role`** (`BR-01`) | Đạt |
| **UI-07 / UI-08 · Hồ sơ cá nhân & Bookmarks** (`/me`, `/me/bookmarks`) | `app/me/page.tsx`, `app/me/bookmarks/page.tsx` | `/me` chỉ gửi `full_name`, `bio`, `avatar_url` qua `PATCH /users/me` (`BR-01`), tự chuyển `/login?next=/me` khi chưa đăng nhập; `/me/bookmarks` phân trang `page_size=10`, hiển thị `"Bài viết không còn khả dụng"` khi `item.article === null` (không lộ metadata bài Draft/Hidden/Deleted) và cho phép `Bỏ lưu` (`saved: false`) | Đạt |
| **UI-01 / UI-02 · Trang chủ, Tìm kiếm & Lọc Tag** (`/`, `/search`, `/tags/[slug]`) | `app/page.tsx`, `app/search/page.tsx`, `app/tags/[slug]/page.tsx` | Hỗ trợ tìm tiêu đề `q`, lọc `tag`, phân trang 10 bài/trang (`NFR-02`); `SearchTagFilter` hỗ trợ tìm kiếm & `"Tải thêm Tag"` cho `>50` Tag kèm nút `"Thử lại"` khi lỗi và giữ lựa chọn hiện tại; `pushFilters` đưa `page=1` khi đổi bộ lọc; `requestSeqRef` chống phản hồi trễ ghi đè input (`BUG-04`); `EmptyState` rõ ràng | Đạt |
| **UI-03 · Chi tiết bài viết & Tương tác** (`/articles/[slug]`) | `app/articles/[slug]/page.tsx`, `components/SafeMarkdown.tsx`, `lib/sanitize.ts`, `lib/media.ts`, `features/interactions/*` | Hiển thị đồng nhất màn `404` khi bài không tồn tại, `DRAFT` người khác hoặc bị ẩn (`BR-03`, `D01-01`); render nội dung qua `highlightAndSanitizeHtml` (2 vòng `sanitizeHtml` trước và sau `highlight.js`, loại bỏ `<script>`, `<iframe>`, `on*`, URL `javascript:`/`data:`, `NFR-05`); `isSafeUrl` & `hydrateAuthenticatedMediaImages` bảo vệ ảnh Draft bằng JWT; hiển thị cụm `VoteControl` (`+1/-1/0`), `BookmarkButton`, `CommentSection` 2 cấp và `series_navigation` | Đạt |
| **UI-09 / UI-10 · Dashboard bài viết & ByteMD Editor** (`/dashboard/articles`, `/editor/new`, `/editor/[id]`) | `app/dashboard/articles/page.tsx`, `app/editor/new/page.tsx`, `app/editor/[id]/page.tsx`, `features/articles/ArticleEditorForm.tsx`, `features/articles/ByteMdEditor.tsx` | ByteMD tích hợp plugin `gfm()` + `highlight()` + `sanitizeByteMdSchema` (`STRICT_TAG_NAMES`) đồng bộ allowlist với trang đọc (`NFR-05`); tự chuyển `split` (`>=1024 px`) sang `tab` (`Viết`/`Xem trước`) ở tablet/mobile; upload ảnh kiểm tra `PNG/JPEG/WebP` (`415`) và `<= 5 MB` (`413`), hydrate ảnh Draft trong live preview; khóa Tag thứ 6 (`BR-04`) kèm bộ chọn `>50` Tag có tìm kiếm; cảnh báo thay đổi chưa lưu (`beforeunload` + `ModalDialog`) và giữ nguyên nội dung trên màn hình khi `401`; Dashboard tách tab `Tất cả / Đã xuất bản / Bản nháp` cùng dialog xác nhận `Đưa về nháp` và `Xóa` (`confirm=true`) | Đạt |

---

## 2. Đối chiếu Tác vụ `T08` — UI Series, Quản trị Kiểm duyệt, Tag, Responsive & Tiếp cận

| Nhóm màn hình / Thành phần | Tệp mã nguồn đã kiểm toán (`frontend/src/`) | Quy tắc & thiết kế đối chiếu | Kết quả kiểm toán |
|---|---|---|---|
| **UI-11 / UI-12 / UI-13 · Quản lý & Chi tiết Series** (`/dashboard/series`, `/dashboard/series/[id]`, `/series/[slug]`) | `app/dashboard/series/page.tsx`, `app/dashboard/series/[id]/page.tsx`, `features/series/SeriesEditorForm.tsx`, `app/series/[slug]/page.tsx` | Danh sách Series của tôi dùng `GET /series?scope=mine`, xóa có `ModalDialog` xác nhận giữ nguyên bài viết; `SeriesEditorForm` lọc bài đủ điều kiện qua `GET /me/articles?status=PUBLISHED&exclude_hidden=true&page_size=50` hỗ trợ tìm kiếm & `"Tải thêm bài viết"` (`>50` bài, `BR-08`); sắp xếp thứ tự bằng cả kéo-thả lẫn nút bàn phím `ArrowUp`/`ArrowDown` (`NFR-09`); giữ hiển thị thành viên tạm chuyển `DRAFT`/`HIDDEN`/`DELETED` (`D01-06`); `/articles/[slug]` khóa nút `Bài trước`/`Bài sau` ở hai đầu chuỗi | Đạt |
| **UI-14 · Kiểm duyệt bài viết** (`/admin/articles`) | `app/admin/articles/page.tsx`, `components/StateBlocks.tsx` | Tài khoản `role !== "ADMIN"` nhận `ForbiddenState` (`403`); chỉ lọc `all` (`Published + Hidden`), `visible`, `hidden` — **không có tab hay dữ liệu `DRAFT` của người khác** (`D01-01`); tách riêng hộp thoại `Ẩn bài` / `Bỏ ẩn` / `Xóa vi phạm` bắt buộc nhập lý do (`NFR-11`), gửi kèm `expected_updated_at` và hiển thị nút `"Tải lại trạng thái hiện tại"` khi gặp `409` | Đạt |
| **UI-15 · Quản lý danh mục Tag** (`/admin/tags`) | `app/admin/tags/page.tsx` | Tài khoản `role !== "ADMIN"` nhận `ForbiddenState`; modal Tạo/Sửa có xem trước màu `#RRGGBB` trực tiếp và báo lỗi trùng tên chuẩn hóa (`409`, `BR-10`) ngay dưới trường `Tên Tag`; xóa Tag áp dụng 2 pha (`startDeleteFlow` → `confirmDeleteFlow`) hiển thị `usageCount` trong phạm vi kiểm duyệt và xử lý `409` nếu số lượng vừa thay đổi (`D01-05`) | Đạt |
| **UI-16 · Header, ModalDialog, Responsive & Tiếp cận** (`375/768/1440 px`) | `components/Header.tsx`, `components/ModalDialog.tsx`, `components/StateBlocks.tsx`, `app/globals.css` | `Header` chuyển thanh tìm kiếm + menu ngang sang mobile search & drawer ở `< 768 px`, đóng được bằng `Esc`, chỉ hiện mục `Admin` khi `user.role === "ADMIN"`; `ModalDialog` cài đặt vòng focus `Tab`/`Shift+Tab`, đóng bằng `Esc` (qua `onCloseRef` ổn định) và trả focus về `previousFocusRef.current` (`NFR-09`); `globals.css` đặt `:focus-visible` ring rõ và `.devconnect-prose pre` / `.bytemd-preview pre` có `overflow-x: auto; max-width: 100%` kèm `pre code { width: max-content; min-width: 100%; }` giúp khối mã cuộn ngang độc lập ở `375 px` (`NFR-08`) | Đạt |

---

## 3. Trạng thái CI & Lưu ý tích hợp

- **Kiểm tra GitHub Actions trên PR `#20` (`432a80c`):**
  - `Frontend Lint, Typecheck & Production Build`: **`success`** (`npm ci --ignore-scripts`, `npm run lint`, `npm run typecheck`, `npm run build` và `git diff --exit-code -- tsconfig.json` đạt trên Node `24`).
  - `Backend Lint, Unit Tests & Database Readiness`: **`success`**.
  - Lưu ý liên quan cổng merge PR `#20`: job `PA03 Diagrams, Artifact Verification & Negative Tests` trên `432a80c` hiện báo `failure` (không thuộc code `frontend/` của `T06`/`T08`, nhưng cần nhóm/Quân rà soát trước khi merge PR `#20` vào `develop`).
- **Phạm vi dữ liệu đã kiểm chứng trong biên bản này:** Toàn bộ nhận xét về `T06` và `T08` dựa trên đọc kiểm toán tĩnh 100% các tệp Frontend nêu trên ở `origin/feat/pa04-implementation-and-testing@432a80c` kết hợp trạng thái CI từ xa; việc đối chiếu thực thi trình duyệt chi tiết nằm trong biên bản [`T12-T15-vi04-resolution.md`](T12-T15-vi04-resolution.md).

## 4. Kết luận Owner `T06` & `T08`

- Trần Lê Đức Việt (`24120245`) xác nhận mã nguồn Frontend thuộc phạm vi `T06` và `T08` trên `origin/feat/pa04-implementation-and-testing@432a80c` đáp ứng đầy đủ thiết kế D08, các quy tắc `BR-01`–`BR-10` phía giao diện và `NFR-02/04/05/08/09`, sẵn sàng tích hợp vào `develop` sau khi PR `#20` được Tech Lead duyệt và giải quyết các điểm chặn cổng `T20`.
