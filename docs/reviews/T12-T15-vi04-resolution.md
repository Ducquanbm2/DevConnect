# Hồ sơ Xác nhận `T12` / `T15` & Phương án Xử lý Blocker `T20-B04` (`VI04` — Trình duyệt `N-1`)

- **Owner (`T12`, `T15`, `T20-B04`):** Trần Lê Đức Việt (`24120245`, GitHub `dviet193`)
- **Người duyệt đề xuất Blocker (`T20-B04`) & Reviewer:** Trần Văn Nguyên (`24120205`, Reviewer `T12`/`T15`) · Nguyễn Đức Quân (`24120218`, Tech Lead phê duyệt *Known Limitation* theo quy tắc `T01`)
- **Ngày lập:** 11/12/2026
- **Nguồn đối chiếu:** `origin/feat/pa04-implementation-and-testing@432a80c` (`docs/testing/T12-ui-cases.md`, `tasks/pa04-evidence/t15/results.json`, `docs/PA04-BaoCao-T01-T02.md`) và biên bản cổng nộp `T20` (`docs/reviews/T20-pa04-submission-review.md` trên `origin/docs/T20-pa04-submission-review`).

---

## 1. Xác nhận Owner cho Danh mục 8 Ca Giao diện (`T12`) & Kết quả Thực thi (`T15`)

Đối chiếu `docs/testing/T12-ui-cases.md` và `tasks/pa04-evidence/t15/results.json` (`run_id=t15-20261210T023921Z-0d4809`, `commit=1269203`, `code_diff_sha256=c2d97a497362`, thực thi tại `http://localhost:8080`):

| Mã ca | Mức độ | Nội dung kiểm thử | Yêu cầu | Kết quả ghi nhận | Minh chứng ảnh / JSON |
|---|---|---|---|---|---|
| **VI01** | P1 | Form đăng nhập/đăng ký: `<label>`, `aria-invalid`, báo lỗi cạnh trường, giữ dữ liệu hợp lệ | `US-11 · NFR-09` | **Đạt** | `results.json` (`preserved_user="valid_u"`) |
| **VI02** | P1 | Tìm kiếm, lọc `>50` Tag, phân trang, reset `page=1`, EmptyState, retry lỗi & regression `BUG-04` | `US-02 · BR-07 · NFR-02/09` | **Đạt** | `results.json` (`matched=10`, `tag_load_more_visible=true`) |
| **VI03 ★** | P1 | Tạo Draft bằng ByteMD, upload PNG, khóa Tag thứ 6 (`BR-04`), lưu, mở lại & xuất bản | `US-06/07 · BR-02/03/04/07 · NFR-09` | **Đạt** | `results.json` (`sixth_tag_disabled=true`, `reopened_image_loaded=true`, `guest_image_loaded=true`) |
| **VI04 ★** | P1 | Responsive `375 / 768 / 1440 px` trên 6 route, `<pre>` cuộn ngang, focus trap `Tab`/`Shift+Tab`/`Esc` & đa trình duyệt (`NFR-08`) | `US-01/02/06/07/11 · NFR-08/09` | **Bị chặn** | `results.json` (`54/54` phép đo hiện hành Đạt; thiếu 3 bản `N-1`) + 7 ảnh PNG `ui-*.png` |
| **VI05** | P0 | Render bảng GFM, `highlight.js` & sanitize XSS đồng nhất ở preview và trang đọc | `US-01/06 · NFR-05` | **Đạt** | `results.json` (`preview_xss=0`, `reader_xss=0`, `7` span `hljs-*`) |
| **VI06** | P1 | Đồng bộ Vote & Bookmark sau reload, đổi tài khoản và điều hướng Guest `/login?next=` | `US-03/04 · BR-05/09 · NFR-04` | **Đạt** | `results.json` |
| **VI07** | P1 | Sắp xếp Series (`>50` bài) bằng bàn phím, điều hướng Bài trước/sau & giữ thứ tự khi lỗi | `US-08 · BR-08 · NFR-09` | **Đạt** | `results.json` (`prev_disabled=true`, `members_kept_on_error=true`) |
| **VI08** | P1 | Phân quyền UI Admin (`403` cho User thường), kiểm duyệt bài, xóa Tag 2 pha & lỗi `409` | `US-09/10 · BR-07/10 · NFR-04/09` | **Đạt** | `results.json` + `ui-admin-articles-1440.png` |

- Tổng cộng: **7/8 ca `Đạt`** (bao gồm toàn bộ ca `P0` thuộc UI là `VI05` và 1 ca đặc tả sâu `VI03 ★`), **1/8 ca `Bị chặn`** (`VI04 ★`, mức ưu tiên `P1`), `0` ca `Không đạt`, `0` ca `Chưa chạy`.
- Cả 2 ca đặc tả sâu (`VI03 ★`, `VI04 ★`) đều có đủ 6 trường (`Context`, `Input`, `Expected Output`, `Steps`, `Actual Output`, `Result`) kèm 7 ảnh chụp PNG kiểm chứng trực quan tại `tasks/pa04-evidence/t15/`.

---

## 2. Xử lý Blocker `T20-B04` cho Ca `VI04 ★` (`NFR-08` — Hai phiên bản gần nhất)

### 2.1. Thực trạng kiểm chứng trình duyệt trên máy của Trần Lê Đức Việt (máy thứ 2)
- Ngày 11/12/2026, Owner kiểm tra cấu hình trình duyệt cài đặt sẵn trên máy Windows của Trần Lê Đức Việt:
  - Google Chrome: `159.0.8154.58`
  - Microsoft Edge Stable: `158.0.4370.61`
  - Microsoft Edge Beta: `160.0.4443.8`
  - Không có sẵn bộ cài đóng băng của 3 phiên bản ổn định liền trước (`N-1`: `Chrome 158`, `Firefox 158`, `Edge 157`).
- Theo nguyên tắc trung thực kiểm thử (*Honesty Gate* trong `T01` và `T20`), **tuyệt đối không tự đổi trạng thái `VI04` thành `Đạt` khi chưa thực thi thực tế trên 3 phiên bản `N-1`**.

### 2.2. Hai phương án xử lý theo Biên bản `T20` (`T20-B04`)

Theo `docs/reviews/T20-pa04-submission-review.md` §2 (`T20-B04`), nhóm cần chọn 1 trong 2 phương án hợp lệ:

#### Phương án A — Chạy kiểm thử bổ sung trên 3 phiên bản `N-1` (nếu có máy/container cài bản cũ)
- **Điều kiện cần:** Cần Docker/VM hoặc bộ cài offline cho `Chrome N-1`, `Firefox N-1`, `Edge N-1` kết nối vào cùng build tích hợp qua `http://localhost:8080`.
- **Thực hiện:** Chạy lại bước 1 của `VI04` (`6` route × `3` viewport `1440/768/375 px` × `3` bản `N-1` = thêm `54` phép đo), lưu phiên bản thực tế vào `tasks/pa04-evidence/t15/results.json`, cập nhật `VI04` và `NFR-08` từ `Bị chặn` sang `Đạt`, rồi chạy `scripts/build_pa04.py` và `scripts/verify_pa04.py`.

#### Phương án B (Đề xuất của Owner `T15`) — Phê duyệt *Known Limitation* kèm Đánh giá rủi ro cho `VI04`
Theo quy tắc `T01` (§4 `docs/PA04-BaoCao-T01-T02.md`): `VI04` là ca mức **`P1`** (không có lỗi `Critical`/`High` chức năng còn mở), và mọi phép đo trên 3 trình duyệt hiện hành đều đã đạt 100%. Owner đề xuất Tech Lead (**Nguyễn Đức Quân**) phê duyệt **Chấp nhận giới hạn môi trường (*Known Limitation*)** với căn cứ kỹ thuật và đánh giá rủi ro sau:

1. **Bằng chứng đã đạt trên 3 engine trình duyệt tách biệt:**
   - Đã chạy và đạt **`54/54` phép đo** (`6` trang: `/`, `/search`, `/articles/kien-truc-3-tang-voi-fastapi-va-postgresql-15`, `/login`, `/editor/new`, `/dashboard/articles` × `3` viewport: `375×812`, `768×1024`, `1440×900` × `3` trình duyệt thực tế: `Chromium 159.0.8154.6`, `Firefox 159.0`, `Microsoft Edge 158.0.4370.61`) với **`0` tràn ngang** và **`page_errors = []`**.
   - Kiểm chứng bổ sung đạt: `<pre>` cuộn ngang độc lập tại `375 px` (`code_scroll_375_verified=true`), vòng focus bàn phím `Tab` / `Shift+Tab` và nhấn `Esc` trả focus đúng nút mở trong `ModalDialog` (`dialog_tab_wrap=true`, `dialog_shift_tab_wrap=true`, `dialog_esc_focus_return=true`).
   - Toàn bộ file HTML báo cáo PA04 cũng đã được mở kiểm tra offline thành công trên thêm 1 máy Windows độc lập bằng `Chrome 159.0.8154.58` và `Edge 158.0.4370.61` (xem [`T19-html-cross-machine-verification.md`](T19-html-cross-machine-verification.md)).
2. **Phân tích tính tương thích ngược với phiên bản `N-1` (Đánh giá rủi ro):**
   - Kiểm tra trực tiếp mã nguồn `frontend/src/` xác nhận giao diện chỉ dùng các chuẩn CSS/Web lâu đời đã ổn định qua nhiều chu kỳ phát hành: TailwindCSS Flexbox/Grid, `overflow-x: auto`, `max-width: 100%`, `DOMParser`, `fetch`/`URL.createObjectURL`, chuẩn DOM `keydown`/`focus()` và React 19 / Next.js 16 (không phụ thuộc API thử nghiệm chỉ xuất hiện từ phiên bản `N`).
   - **Mức độ rủi ro còn lại:** **Thấp (Low)** — xác suất phát sinh lỗi layout/JS trên `Chrome N-1`, `Firefox N-1`, `Edge N-1` rất thấp do Chromium (`158`→`159`), Firefox (`158`→`159`) và Edge (`157`→`158`) giữ nguyên hành vi đối với các thuộc tính CSS/DOM đã dùng.
3. **Biện pháp giảm thiểu & Kế hoạch theo dõi:**
   - Giữ nguyên trạng thái `VI04 = Bị chặn` trong bảng 40 ca và `NFR-08 = Bị chặn (đã kiểm 3 trình duyệt bản hiện hành; thiếu môi trường N-1)` trong báo cáo PA04 — **không khai khống `Đạt`**.
   - Đưa nội dung *Known Limitation* này vào Mục Kết luận / Known Issues của báo cáo PA04 (`submissions/PA04/24120218_24120486_24120245_24120205.md`) và rebuild HTML nếu Tech Lead chọn Phương án B.

---

## 3. Khung Xác nhận Quyết định cho Blocker `T20-B04`

| Vai trò | Họ tên | Quyết định chọn phương án (`A` hoặc `B`) | Trạng thái |
|---|---|---|---|
| **Owner `T12` / `T15` / `VI04`** | Trần Lê Đức Việt (`24120245`) | Đề xuất **Phương án B** (giữ nguyên `VI04 = Bị chặn` trung thực + đính kèm *Known Limitation* & đánh giá rủi ro Thấp) | Đã lập hồ sơ (`11/12/2026`) |
| **Reviewer `T12` / `T15`** | Trần Văn Nguyên (`24120205`) | Đối chiếu lại `results.json` & cập nhật mục *Known Issues* nếu Quân duyệt Phương án B | Chờ xác nhận |
| **Tech Lead (`T01` / `T20-B04`)** | Nguyễn Đức Quân (`24120218`) | Phê duyệt ngoại lệ *Known Limitation* cho `VI04` (hoặc chỉ định chạy Phương án A nếu cung cấp môi trường `N-1`) | Chờ phê duyệt |
