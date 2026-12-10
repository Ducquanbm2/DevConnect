# Báo cáo Kiểm toán & Xác nhận Owner T07 — Series, Tag & Admin Moderation

- **Người phụ trách (Owner):** Trần Nhật Trường (`24120486`, GitHub `TNTruong196`)
- **Người review (Reviewer):** Nguyễn Đức Quân (`24120218`)
- **Ngày rà soát:** 10/12/2026
- **Phạm vi:** `US-08`, `US-09`, `US-10`; `BR-07`, `BR-08`, `BR-10`; `NFR-02`, `NFR-04`, `NFR-06`, `NFR-11`.
- **Nguồn mã nguồn được kiểm toán:** Nhánh tích hợp tạm `origin/feat/pa04-implementation-and-testing` (`432a80c`) đối chiếu với `docs/api/content-contract.md` (PA03 D10) và `ADR-0001` (`D01-01`, `D01-05`, `D01-06`) trên `origin/develop` (`bf0e874`).
- **Ghi chú phụ thuộc Gitflow (`T03`, `T04`):** Do `T03` và `T04` chưa được merge vào `develop`, tài liệu này ghi nhận kết quả kiểm toán trực tiếp của Owner đối với toàn bộ mã nguồn & unit test `T07` sẵn sàng tích hợp PR vào `develop` mà không vi phạm ranh giới module.

---

## 1. Đối chiếu Endpoint & Tầng nghiệp vụ (`T07` vs Contract D10)

| Endpoint | Tệp Router / Service | Quy tắc bắt buộc | Kết quả kiểm toán code |
|---|---|---|---|
| `GET /api/v1/series` & `GET /api/v1/series/{slug}` | `endpoints/series.py` → `series_service._build_series_detail` | Phân tách phản hồi Public vs Owner (`as_owner`): màn công khai chỉ trả bài `PUBLISHED` không ẩn, chưa xóa kèm `navigation` (`previous_slug`/`next_slug`); bài chuyển về `DRAFT` vẫn giữ `memberships` cho Owner nhưng biến mất khỏi màn công khai (`D01-06`, `BR-08`) | Đạt (0 SQL trong router) |
| `POST /api/v1/series` & `PUT /api/v1/series/{id}` | `endpoints/series.py` → `series_service.create_series` / `update_series` | Kiểm quyền sở hữu Series (`403`), kiểm toàn bộ `article_ids` thuộc chủ Series (`403 SERIES_ARTICLE_FORBIDDEN`) và đang `PUBLISHED` cho bài thêm mới (`422 SERIES_ARTICLE_INVALID`), khóa hàng bằng `with_for_update()` và rollback khi lỗi (`NFR-06`) | Đạt |
| `DELETE /api/v1/series/{id}` | `endpoints/series.py` → `series_service.delete_series` | Yêu cầu `confirm=true` (`422`); kiểm ownership (`403`); xóa Series & `series_articles` nhưng bảo toàn toàn bộ bài viết trong `articles` (`TR09`) | Đạt |
| `GET /api/v1/tags` | `endpoints/tags.py` → `tag_service.list_public_tags` | Phân trang `le=50` (`NFR-02`), tìm kiếm theo `q` (escape `%`/`_`) khớp `normalized_name`/`slug` (`BUG-08`), không lộ số lượng bài riêng tư/Draft | Đạt |
| `GET /api/v1/admin/articles` | `endpoints/admin.py` → `admin_service.list_admin_articles` | Yêu cầu `require_admin` (`403` với `USER`); lọc cứng `Article.status == "PUBLISHED"` và `deleted_at IS NULL` — **tuyệt đối không lộ bài `DRAFT`** (`D01-01`, `BR-03`) | Đạt |
| `PATCH /api/v1/admin/articles/{id}/moderation` | `endpoints/admin.py` → `admin_service.moderate_article` | Kiểm `require_admin`, `with_for_update()`, từ chối `DRAFT`/đã xóa (`404`), kiểm optimistic locking `expected_updated_at` (`409 ARTICLE_STATE_CHANGED`), yêu cầu `confirm_delete=true` cho `delete` (`422`), giữ `is_hidden=True` kể cả khi owner sửa (`BR-07`), ghi audit log qua `log_moderation_event` (`NFR-11`) | Đạt |
| `POST /api/v1/admin/tags` & `PUT /api/v1/admin/tags/{id}` | `endpoints/admin.py` → `admin_service.create_tag` / `update_tag` | Chuẩn hóa `name.strip().lower()` (`normalized_name`), chặn trùng không phân biệt hoa/thường cả ở tầng service lẫn `IntegrityError` (`409 TAG_NAME_EXISTS`, `BR-10`) | Đạt |
| `DELETE /api/v1/admin/tags/{id}` | `endpoints/admin.py` → `admin_service.delete_tag` | Xóa Tag 2 pha theo phạm vi kiểm duyệt (`usage_count` chỉ đếm `PUBLISHED` chưa xóa, không đếm `DRAFT`); chưa `confirm` → `409 TAG_DELETE_CONFIRMATION_REQUIRED`; thiếu `expected_usage` → `422`; sai `expected_usage` → `409 TAG_USAGE_CHANGED`; xóa Tag chỉ gỡ `article_tags` và giữ nguyên bài viết (`D01-05`, `TR12`) | Đạt |

---

## 2. Đối chiếu Bộ Unit Test (`backend/tests/`) & Evidence `T14`

| Tệp test | Phạm vi kiểm thử đã rà soát | Ca `T11` liên kết | Kết quả tham chiếu (`1269203`, `code_diff_sha256=c2d97a497362`) |
|---|---|---|---|
| `backend/tests/test_series.py` (114 dòng) | Tạo/cập nhật/đảo thứ tự Series, chặn bài của User B (`403`), rollback lỗi, che bài chuyển về Draft trên màn công khai, xóa Series có xác nhận & bảo toàn bài viết | `TR08`, `TR09` | Đạt trong bộ `54 passed` (`pytest`) & `t14-20261210T023709Z-2954c1` |
| `backend/tests/test_admin_tags.py` (182 dòng) | Admin ẩn/bỏ ẩn/xóa bài, chặn `DRAFT` khỏi Admin list/moderation, giữ `is_hidden` khi owner sửa, `409 ARTICLE_STATE_CHANGED`, tạo/sửa Tag trùng (`409`), xóa Tag 2 pha (`usage_count` không đếm Draft), phân trang/tìm kiếm `>50` Tag & escape wildcard (`BUG-08`) | `TR10`, `TR11`, `TR12` | Đạt trong bộ `54 passed` (`pytest`) & `t14-20261210T023709Z-2954c1` |

---

## 3. Lưu ý kỹ thuật & Điều kiện bàn giao `T07`

1. **Lưu ý style SQLAlchemy 2.0 (Minor):** Tại `backend/app/services/series_service.py` (`update_series`), đoạn `db.query(SeriesArticle).filter(SeriesArticle.series_id == series.id).delete()` đang dùng API legacy SQLAlchemy 1.x thay vì `db.execute(delete(SeriesArticle).where(...))`. Chức năng hoạt động đúng trong SQLAlchemy 2.0, ghi nhận để chuẩn hóa khi refactor nhẹ.
2. **Điều kiện đóng cổng `T07`:**
   - Cần **Nguyễn Đức Quân** review & approve PR tích hợp code vào `develop`.
   - Cần **GitHub Actions CI (`backend-ci`) xanh** trên clean commit (`git_dirty=false`) và xác minh Compose.
