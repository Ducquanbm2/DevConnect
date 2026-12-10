# Biên bản Code Review T05 — Tương tác Backend & UI (Comment, Vote, Bookmark)

- **Người review:** Trần Nhật Trường (`24120486`, GitHub `TNTruong196`)
- **Ngày review:** 10/12/2026
- **Gói được review:** `T05` — *Cài đặt tương tác và unit test* (Owner: Trần Văn Nguyên · `24120205`; mã nguồn trên nhánh `origin/feat/pa04-implementation-and-testing` @ `432a80c`)
- **Tệp đã rà soát trực tiếp:**
  - Backend: `endpoints/bookmarks.py`, `endpoints/votes.py`, `endpoints/comments.py`, `schemas/interaction.py`, `services/interaction_service.py`, `tests/test_interactions.py`
  - Frontend: `features/interactions/BookmarkButton.tsx`, `VoteControl.tsx`, `CommentSection.tsx`
- **Căn cứ đối chiếu:** `docs/DEVELOPMENT_PROCESS.md`, `docs/adr/0001-pa03-baseline-decisions.md` (`D01-03`, `D01-07`, `D01-08`), `US-03/04/05`, `BR-05/06/07/09`, `NFR-02/04/05/06/09`.

---

## 1. Bảng kiểm tra Kiến trúc, Nghiệp vụ & An toàn

| Hạng mục kiểm tra | Tệp đối chiếu | Kết quả | Bằng chứng kiểm tra trong code |
|---|---|---|---|
| Phân lớp 3 tầng (0 SQL trong router) | `bookmarks.py`, `votes.py`, `comments.py` | Đạt | Router chỉ validate schema/params, gọi `interaction_service` và đóng gói response chuẩn. |
| Kiểu dữ liệu chặt chống ép kiểu `bool`/`int` | `schemas/interaction.py` | Đạt | `VoteWriteRequest` dùng `StrictInt` + `extra="forbid"` (`value in (-1, 0, 1)`); `BookmarkWriteRequest` dùng `StrictBool` + `extra="forbid"`. |
| Vote idempotent, hủy vote xóa dòng & tính điểm cùng transaction (`D01-07`, `BR-05/09`) | `interaction_service.py` (`cast_vote`) | Đạt | Dùng `with_for_update()`, vòng retry bắt `IntegrityError`, `value=0` xóa dòng `votes`, tính `COALESCE(SUM(Vote.value), 0)` trước `commit()`. |
| Bookmark chống trùng đồng thời & ẩn bài bị kiểm duyệt (`D01-08`, `BR-05/07`) | `interaction_service.py` (`set_bookmark`, `list_my_bookmarks`) | Đạt | Bắt `IntegrityError` khi lưu đồng thời (`NG02`); cho phép `saved=False` kể cả khi bài đã bị ẩn; `list_my_bookmarks` trả `article: null` cho bài không còn public. |
| Bình luận tối đa 2 cấp & logical delete (`D01-03`, `BR-06`) | `interaction_service.py` (`add_comment`, `delete_comment`, `_serialize_comment`) | Đạt | Khóa dòng cha bằng `with_for_update()`; chặn `parent_id` khác bài (`404`); chặn cấp 3 (`400 BUSINESS_RULE_VIOLATION`); chặn reply cha `is_deleted=True` (`400`); chỉ chủ bình luận hoặc Admin xóa được (`403`); xóa giữ nguyên reply con, đổi nội dung thành `"Bình luận đã bị xóa"` và ẩn `author: null`. |
| Giao diện an toàn XSS & bảo toàn text lỗi (`NFR-05`, `NFR-09`) | `CommentSection.tsx`, `VoteControl.tsx`, `BookmarkButton.tsx` | Đạt | Render `{root.content}` và `{reply.content}` dạng React text node thuần (không `dangerouslySetInnerHTML`); giữ nguyên nội dung textarea khi lỗi; ẩn nút Trả lời ở cấp 2; Guest bị chuyển hướng `/login?next=...`. |
| Unit tests & Concurrency test (`pytest`) | `tests/test_interactions.py` | Đạt | Bao phủ bookmark tuần tự/đồng thời (`ThreadPoolExecutor`), ẩn bài trả `article=None`, chuỗi vote `+1 → -1 → 0`, bình luận 2 cấp và xóa mềm. |

---

## 2. Phát hiện chi tiết (Findings)

| Mã | Mức độ | Vị trí | Phát hiện & Đề xuất | Owner |
|---|---|---|---|---|
| **T05-F01** | Minor | `backend/app/services/interaction_service.py` (`set_bookmark`, nhánh `saved=False`) | Nhánh `saved=True` đã bắt `IntegrityError` khi gọi đồng thời, nhưng nhánh `saved=False` đang gọi `select` rồi `db.delete(existing)` không dùng `with_for_update()` hoặc câu `DELETE` trực tiếp; hai request bỏ lưu đồng thời có thể gặp `StaleDataError`. Khuyến nghị dùng `delete(Bookmark).where(...)` để idempotent tuyệt đối dưới tải đồng thời. | Nguyên |
| **T05-F02** | Minor | `frontend/src/features/interactions/CommentSection.tsx` | Thao tác `Xóa` bình luận thực thi trực tiếp chưa có bước xác nhận ngắn (khác với xóa Article/Series dùng `ModalDialog`). Không bắt buộc theo SRS, ghi nhận như cải tiến UX tùy chọn. | Nguyên |
| **T05-F03** | **Gate Blocker** | Quy trình Git & CI | Mã nguồn `T05` hiện nằm chung trên nhánh chưa merge `origin/feat/pa04-implementation-and-testing` (`432a80c`), chưa có PR vào `develop` với GitHub Actions CI xanh cho cả Backend và Frontend. *(Máy review không có Docker local nên không tự chạy Compose; cần CI xanh từ xa trước khi đóng cổng `T05`.)* | Nguyên / Quân |

---

## 3. Kết luận Review cho `T05`

- **Đánh giá mã nguồn:** **Đạt chuẩn nghiệp vụ, concurrency và bảo mật (`Approve code with minor notes`)** — 0 lỗi `Critical`/`High`.
- **Trạng thái nghiệm thu cổng `T05`:** **Chưa đóng cổng (`Pending PR + Remote CI`)** cho tới khi mã nguồn được mở PR vào `develop` và vượt qua CI `backend-ci` + `frontend-ci` trên GitHub Actions.
