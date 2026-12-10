# Báo cáo Kiểm toán & Xác nhận Owner T04 — Article, Search & Upload

- **Người phụ trách (Owner):** Trần Nhật Trường (`24120486`, GitHub `TNTruong196`)
- **Người review (Reviewer):** Nguyễn Đức Quân (`24120218`)
- **Ngày rà soát:** 10/12/2026
- **Phạm vi:** `US-01`, `US-02`, `US-06`, `US-07`; `BR-02`, `BR-03`, `BR-04`, `BR-07`; `NFR-02`, `NFR-04`, `NFR-05`, `NFR-06`.
- **Nguồn mã nguồn được kiểm toán:** Nhánh tích hợp tạm `origin/feat/pa04-implementation-and-testing` (`432a80c`) đối chiếu với contract PA03 D10 (`docs/api/content-contract.md`) và `ADR-0001` trên `origin/develop` (`bf0e874`).
- **Ghi chú phụ thuộc Gitflow (`T03`):** Do `T03` (Auth, `api/deps.py`, Alembic migration `0001_initial_schema`, `models/media.py`) chưa được merge vào `develop`, Owner không tách/sao chép code thuộc module của Quân sang PR riêng để giữ đúng ranh giới module (`docs/DEVELOPMENT_PROCESS.md §1`). Tài liệu này ghi nhận kết quả kiểm toán trực tiếp toàn bộ mã nguồn & unit test thuộc phạm vi `T04` sẵn sàng cho tích hợp PR `develop`.

---

## 1. Đối chiếu Endpoint & Tầng nghiệp vụ (`T04` vs Contract D10)

| Endpoint | Tệp Router / Service | Quy tắc bắt buộc | Kết quả kiểm toán code |
|---|---|---|---|
| `GET /api/v1/articles` | `endpoints/articles.py` → `article_service.list_public_articles` | Lọc đồng thời `PUBLISHED`, `is_hidden=False`, `deleted_at IS NULL` (`BR-07`); tìm tiêu đề không phân biệt hoa/thường + escape `%`/`_` (`_escape_like`); lọc theo `tag`; phân trang mặc định 10, tối đa 50 (`NFR-02`) | Đạt (0 SQL trong router) |
| `GET /api/v1/me/articles` | `endpoints/articles.py` → `article_service.list_my_articles` | Yêu cầu JWT (`401` nếu thiếu); chỉ trả bài chưa xóa mềm của chính `current_user`; hỗ trợ `q`, `status`, `exclude_hidden`, phân trang `le=50` | Đạt |
| `GET /api/v1/articles/{slug}` | `endpoints/articles.py` → `article_service.get_article_by_slug` | Guest/User B/**Admin** truy cập Draft hoặc bài ẩn/xóa nhận `404 ARTICLE_NOT_FOUND` (`BR-03`, `D01-01`); chỉ Owner đọc được Draft với `Cache-Control: private, no-store`; `content_html` đã sanitize chống XSS (`NFR-05`) | Đạt |
| `POST /api/v1/articles` | `endpoints/articles.py` → `article_service.create_article` | Gán `author_id = current_user.id`; validate `<= 5` Tag (`BR-04`), không trùng `tag_ids`, tồn tại trong DB (`with_for_update`), rollback khi lỗi (`NFR-06`); kiểm ownership ảnh local `/api/v1/media/{uuid}` (`403` nếu lấy ảnh người khác) | Đạt |
| `PUT /api/v1/articles/{id}` | `endpoints/articles.py` → `article_service.update_article` | Chỉ `article.author_id == current_user.id` (`403 FORBIDDEN` cho cả User B và Admin theo `BR-02`); từ chối publish khi nội dung rỗng (`422`); giữ nguyên 5 Tag cũ khi cập nhật 6 Tag thất bại | Đạt |
| `DELETE /api/v1/articles/{id}` | `endpoints/articles.py` → `article_service.delete_article` | Yêu cầu `confirm=true` (`422` nếu thiếu); kiểm tra `author_id == current_user.id` (`403`); dùng soft delete `deleted_at` (`D01-02`) | Đạt |
| `POST /api/v1/uploads/images` | `endpoints/uploads.py` → `media_service.upload_image` | Kiểm tra extension + declared MIME (`415 IMAGE_TYPE_UNSUPPORTED`), giới hạn `5 MB` đọc theo chunk (`413 FILE_TOO_LARGE`), kiểm Pillow `verify()` + `load()` bắt cả `SyntaxError`/`EOFError` (`422 IMAGE_INVALID`, fix `BUG-03`), giới hạn pixel, tự sinh `storage_key`, kiểm path traversal | Đạt |
| `GET /api/v1/media/{id}` | `endpoints/uploads.py` → `media_service.get_media_for_serving` | Ảnh chưa gắn bài hoặc gắn bài `DRAFT`/ẩn/xóa chỉ Owner đọc `200`, Guest/User B/**Admin** nhận `404`; bài public cho phép đọc `200` với header `X-Content-Type-Options: nosniff` | Đạt |

---

## 2. Đối chiếu Bộ Unit Test (`backend/tests/`) & Evidence `T14`

| Tệp test | Các hàm kiểm thử chính | Ca `T11` liên kết | Kết quả tham chiếu (`1269203`, `code_diff_sha256=c2d97a497362`) |
|---|---|---|---|
| `backend/tests/test_articles.py` (271 dòng) | Vòng đời Draft/Published/Soft Delete, chặn Guest/B/Admin đọc Draft (`404`), chặn B & Admin sửa bài của A (`403`), chặn 6 Tag + giữ nguyên 5 Tag cũ, tìm kiếm + escape `%`/`_`, phân trang `>50` bài tác giả (`BUG-08`) | `TR01`, `TR02`, `TR03`, `TR04`, `TR05` | Đạt trong bộ `54 passed` (`pytest`) & `t14-20261210T023709Z-2954c1` |
| `backend/tests/test_uploads.py` (150 dòng) | Sai MIME (`415`), PNG giả (`422`), PNG hỏng IDAT CRC (`422`, regression `BUG-03`), >5 MB (`413`), ảnh orphan/Draft chặn Guest/B/Admin (`404`), chặn User B gắn ảnh của A (`403`), đọc công khai sau publish với `nosniff` | `TR03`, `TR06`, `TR07` | Đạt trong bộ `54 passed` (`pytest`) & `t14-20261210T023709Z-2954c1` |

---

## 3. Lưu ý kỹ thuật & Điều kiện bàn giao `T04`

1. **Lưu ý kỹ thuật đã kiểm tra:** Trong `media_service.upload_image`, việc thay đổi tạm `Image.MAX_IMAGE_PIXELS` diễn ra hoàn toàn đồng bộ sau khi đọc xong `await file.read()` và khôi phục trong `finally`, không có `await` xen giữa nên an toàn trong event loop đơn luồng Python; khuyến nghị dài hạn vẫn nên tách xử lý Pillow sang threadpool riêng nếu tải upload tăng cao.
2. **Điều kiện đóng cổng `T04`:**
   - Cần **Nguyễn Đức Quân** review & approve PR tích hợp code (`T03 + T04 + ...`) vào `develop`.
   - Cần **GitHub Actions CI (`backend-ci`) chạy xanh** trên clean commit (`git_dirty=false`) và xác minh Compose (máy của Owner hiện chưa cài Docker/PostgreSQL local nên không tự chạy lại Compose trực tiếp).
