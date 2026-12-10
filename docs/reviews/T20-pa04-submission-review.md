# Biên bản Review Cổng Nộp PA04 (`T20`) — Gói nộp 1 Markdown + 1 HTML

- **Người review (Gate Reviewer `T20`):** Trần Nhật Trường (`24120486`, GitHub `TNTruong196`)
- **Owner `T20` (Người nộp LMS):** Nguyễn Đức Quân (`24120218`)
- **Ngày tiền kiểm:** 10/12/2026 *(Hạn nội bộ: 11/12/2026 · Hạn nộp kế hoạch: 18:00 ngày 12/12/2026 · LMS đóng: 00:00 ngày 13/12/2026)*
- **Gói nộp ứng viên được kiểm định:** Nhánh `origin/feat/pa04-implementation-and-testing` (`432a80c`):
  - `submissions/PA04/24120218_24120486_24120245_24120205.md` (`49.256` bytes)
  - `submissions/PA04/24120218_24120486_24120245_24120205.html` (`1.313.998` bytes, self-contained offline HTML)

---

## 1. Kết quả chạy kiểm định tự động độc lập (`scripts/verify_pa04.py`)

Người review đã checkout độc lập bản `origin/feat/pa04-implementation-and-testing` (`432a80c`) vào worktree tạm và chạy trực tiếp `python3 scripts/verify_pa04.py`:

```text
PA04 Verification PASSED: 38/40 Đạt, 2/40 Bị chặn (Q08, VI04), 10/10 deep specs,
11/11 US, 10/10 BR, 12/12 NFR, 7/7 SHA-256 matched images, 8 valid anchors,
commit 1269203 (c2d97a497362), 0 leaked secrets.
(exit code: 0)
```

| Tiêu chí kỹ thuật của gói MD/HTML | Kết quả | Chi tiết xác minh |
|---|---|---|
| Định dạng tên file nộp (1 MD + 1 HTML) | Đạt | `24120218_24120486_24120245_24120205.md` và `.html` |
| Độ khớp 40 ca giữa MD và JSON evidence | Đạt | `38/40` Đạt, `2/40` Bị chặn (`Q08`, `VI04`), `0` Không đạt, `0` Chưa chạy |
| 10 đặc tả sâu đủ 6 trường (`★`) | Đạt | `10/10` đầy đủ `Context, Input, Expected Output, Steps, Actual Output, Result` |
| Ma trận truy vết hai chiều | Đạt | `11/11` US · `10/10` BR · `12/12` NFR đầy đủ; diễn giải `BR-05`/`BR-09` chính xác |
| Độ khớp ảnh nhúng base64 HTML ↔ PNG đĩa | Đạt | `7/7` ảnh khớp SHA-256, `8` anchor mục lục hợp lệ, `0` secret rò rỉ |
| Tính trung thực nghiệm thu (Honesty Gate) | Đạt | Báo cáo không khai khống `40/40 Đạt` khi còn 2 ca `Bị chặn` |

---

## 2. 5 Điểm chặn (Blockers / Required Actions) trước khi được phép nộp LMS

| Mã | Mức độ | Vị trí | Mô tả vấn đề cần xử lý | Owner xử lý |
|---|---|---|---|---|
| **T20-B01** | **Blocker** | `submissions/PA04/24120218_24120486_24120245_24120205.md` | **Thiếu Bảng thành viên & tỷ lệ `% đóng góp thực tế`** có xác nhận của 4 thành viên. Sheet `PA04` (`T18`, `T20`) yêu cầu bắt buộc *"tổng hợp MD và bảng đóng góp thực tế"* và *"Đối chiếu MD/HTML, % đóng góp xác nhận thực tế"*. Hiện báo cáo chỉ liệt kê 1 dòng 4 MSSV ở phần đầu. | Cả nhóm chốt % → Nguyên/Quân cập nhật MD & rebuild HTML |
| **T20-B02** | **Blocker** | `Q08` (`NFR-10`) & Cổng `T09` | **`Q08` đang `Bị chặn`** vì chưa mở PR vào `develop` để chạy GitHub Actions CI từ xa (`ci_for_tested_commit.verified = false`). Cần mở PR vào `develop`, xác nhận CI xanh và cập nhật `Q08` → `Đạt`. | Quân / Nguyên |
| **T20-B03** | **Major** | Nguồn gốc phiên bản (`commit 1269203`, `git_dirty=true`) | Toàn bộ JSON minh chứng và báo cáo đang tham chiếu bản working tree bẩn `1269203 (git_dirty=true, c2d97a497362)`. Cần tái xác nhận trên một **clean commit (`git_dirty=false`)** trùng với commit chạy CI xanh. | Nguyên / Quân |
| **T20-B04** | **Major** | `VI04` (`NFR-08`) | **`VI04` đang `Bị chặn`** do thiếu 3 phiên bản trình duyệt `N-1` (`Chrome N-1`, `Firefox N-1`, `Edge N-1`). Cần chọn 1 trong 2 phương án trước 11/12: (a) chạy bổ sung trên môi trường có bản `N-1` để chuyển `VI04` sang `Đạt`, hoặc (b) bổ sung quyết định chấp nhận *Known Limitation* kèm đánh giá rủi ro được **Nguyễn Đức Quân** phê duyệt theo quy tắc `T01`. | Việt / Quân |
| **T20-B05** | **Gate Blocker** | Mục `8.2` dòng 7 & Google Sheet `PA04` | Mục `8.2` dòng 7 đang ghi *"Chưa có biên bản phê duyệt / xác nhận nộp cuối trong kho mã"*. Sau khi xử lý `T20-B01` → `T20-B04`, rebuild HTML bằng `scripts/build_pa04.py`, chạy lại `scripts/verify_pa04.py` pass và cập nhật liên kết biên bản duyệt + PR trên Google Sheet, Trần Nhật Trường sẽ ký duyệt cuối `T20` để Quân nộp bài. | Quân / Trường |

---

## 3. Kết luận Cổng `T20`

- **Trạng thái hiện tại:** **CHƯA DUYỆT NỘP BÀI (`HOLD / REQUEST CHANGES`)** — gói MD/HTML đã đạt chuẩn kỹ thuật xuất bản (`verify_pa04.py` exit `0`, 7/7 SHA-256 ảnh, 0 secret), nhưng cần khép kín `T20-B01` → `T20-B05` trước hạn nội bộ **11/12/2026** để đủ điều kiện nộp LMS lúc **18:00 ngày 12/12/2026**.
