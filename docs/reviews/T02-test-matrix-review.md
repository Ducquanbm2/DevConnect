# Biên bản Review T02 — Danh mục 40 ca kiểm thử & Ma trận truy vết PA04

- **Người review:** Trần Nhật Trường (`24120486`, GitHub `TNTruong196`)
- **Ngày review:** 10/12/2026
- **Gói được review:** `T02` — *Lập danh mục 40 case và ma trận truy vết* (Owner: Trần Văn Nguyên · `24120205`)
- **Tài liệu đối chiếu:**
  - `docs/PA04-BaoCao-T01-T02.md` trên `origin/docs/DEV-05-pa04-t01-t02-test-plan` (`34fad12`) — đã kiểm tra trùng khớp nội dung 100% với bản trên `origin/feat/pa04-implementation-and-testing` (`432a80c`).
  - Baseline `origin/develop` (`bf0e874`): `docs/DevConnect-AnalysisReport.md`, `docs/adr/0001-pa03-baseline-decisions.md` (`D01-01…D01-16`), `docs/PA03-DesignReport.md`, `docs/api/content-contract.md`.

---

## 1. Kết quả kiểm tra định lượng & tính đối xứng hai chiều

| Hạng mục kiểm tra | Yêu cầu (Sheet `PA04` / `T01`) | Thực tế trong `PA04-BaoCao-T01-T02.md` | Kết luận |
|---|---|---|---|
| Tổng số ca kiểm thử | 40 ca riêng biệt | **40 ca** (`Q01–Q08`, `TR01–TR12`, `VI01–VI08`, `NG01–NG12`) | Đạt |
| Phân bổ theo thành viên | Quân 8 · Trường 12 · Việt 8 · Nguyên 12 | Quân **8** · Trường **12** · Việt **8** · Nguyên **12** | Đạt |
| Số ca đặc tả sâu (`★`) | 10 ca (2 + 3 + 2 + 3) | **10 ca**: `Q03, Q06` · `TR03, TR06, TR08` · `VI03, VI04` · `NG02, NG06, NG11` | Đạt |
| Phân cấp ưu tiên thực thi | Đủ nhóm `P0 / P1 / P2` | **18 `P0`**, **19 `P1`**, **3 `P2`** (tổng 40) | Đạt |
| Bao phủ User Story | `11/11` (`US-01` → `US-11`) | **11/11 US** đều có ca chức năng riêng (ngoài `Q08`) | Đạt |
| Bao phủ Business Rules | `10/10` (`BR-01` → `BR-10`) | **10/10 BR** đều được ánh xạ đầy đủ | Đạt |
| Bao phủ NFR | `12/12` (`NFR-01` → `NFR-12`) | **12/12 NFR** đều có ca kiểm chứng rõ ngưỡng | Đạt |
| Đối xứng hai chiều (§2 ↔ §3) | 0 lệch giữa `Ca → Yêu cầu` và `Yêu cầu → Ca` | Kiểm tra đối chiếu tự động: **0 sai lệch** | Đạt |
| Liên kết tài liệu đối chiếu | Không có đường dẫn hỏng | 4/4 tệp tham chiếu (`DevConnect-AnalysisReport.md`, `ADR-0001`, `PA03-DesignReport.md`, `DevConnect_PhanCong_PA03_PA04.xlsx`) đều tồn tại | Đạt |

---

## 2. Rà soát nghiệp vụ & độ bám sát SRS / ADR-0001 / PA03 v1.1

### 2.1 Điểm đạt yêu cầu cao
- **Phạm vi & Out of Scope (`T01 §1`):** Tách bạch chính xác các tính năng ngoài v1.0 (refresh token/server-side revocation, OAuth, email verification, notification, follow, recommendation, khôi phục soft-delete, object storage production) khớp `ADR-0001` và `PA03 v1.1 §7.3`.
- **Bảo vệ Draft & phân quyền (`BR-02/03/07`, `D01-01`):** `TR03 ★` kiểm tra đúng kịch bản Draft + ảnh thuộc Draft bị chặn `404` đối với cả Guest, User B và **Admin**, đồng thời kiểm rò rỉ trên feed/search và hàng đợi Admin.
- **Vòng đời nội dung, Series, Tag & Kiểm duyệt (`US-06..10`):** `TR05` kiểm tra giới hạn 5 Tag + rollback; `TR06 ★` kiểm đủ `415/422/413`; `TR08 ★` kiểm Series ownership + rollback + che bài chuyển về Draft; `TR10` kiểm giữ `is_hidden` khi owner sửa và xung đột revision `409`; `TR12` kiểm xóa Tag 2 pha theo phạm vi kiểm duyệt.
- **Tương tác (`US-03..05`, `D01-03/07/08`):** `NG01–NG12` bám chuẩn idempotent `saved: bool` cho Bookmark, `value ∈ {-1, 0, 1}` cho Vote (`+1 → -1 → 0` xóa dòng DB), bình luận tối đa 2 cấp (`400` cho cấp 3), logical delete giữ reply con và chặn reply vào cha đã xóa.
- **Kỷ luật nghiệm thu (`T01 §4`):** Phân loại mức độ lỗi (`Critical / High / Medium / Low`) và Exit Criteria rõ ràng; khẳng định rõ `Bị chặn / Chưa chạy` không được thay thế kết quả `Đạt`.

### 2.2 Phát hiện & lưu ý chi tiết cho bước đặc tả sâu (`T10–T13`)

| Mã | Mức độ | Vị trí trong `PA04-BaoCao-T01-T02.md` | Phát hiện & đề xuất bổ sung khi triển khai `T10–T13` | Owner xử lý |
|---|---|---|---|---|
| **T02-F01** | Minor | §2 · `Q03 ★` (dòng 97) | `Q03` nêu kiểm tra route bảo vệ trả `401` với JWT hết hạn, nhưng chưa ghi rõ hành vi khi gửi JWT hết hạn/hỏng tới **route công khai** (`GET /api/v1/articles/{slug}`). Theo `docs/api/content-contract.md`, route công khai cũng phải trả `401` (không hạ cấp ngầm về Guest). Đề xuất bổ sung bước này trong `T10`. | Quân (`T10`) |
| **T02-F02** | Minor | §2 · `TR02` (dòng 109) | `TR02` đã kiểm tìm kiếm tiêu đề không phân biệt hoa/thường và `page_size=51 → 422`, nên ghi rõ thêm kiểm tra **escape ký tự wildcard SQL `%` và `_`** trong `T11` để tránh `q=%` trả toàn bộ bài viết. | Trường (`T11`) |
| **T02-F03** | Minor | §2 · `TR04` (dòng 111) | `TR04` ghi "B không sửa/xóa được bài của A". Trong `T11`, cần bổ sung rõ **Admin cũng nhận `403` khi gọi endpoint tác giả (`PUT/DELETE /api/v1/articles/{id}`)** trên bài của A (Admin chỉ thao tác qua `/api/v1/admin/articles/{id}` trên bài `PUBLISHED`/`HIDDEN` ở `TR10`). | Trường (`T11`) |
| **T02-F04** | Minor | §2 · `TR12` (dòng 119) | `TR12` đã nêu "cảnh báo theo phạm vi kiểm duyệt, yêu cầu xác nhận lại nếu số dùng đã đổi". Trong `T11`, cần nêu rõ điều kiện `usage_count` **chỉ đếm bài không phải Draft (`PUBLISHED`/`HIDDEN` chưa xóa)** theo `docs/api/content-contract.md`, tránh rò rỉ tồn tại bài Draft. | Trường (`T11`) |
| **T02-F05** | Process | Đầu trang & nhánh Git | Tệp `docs/PA04-BaoCao-T01-T02.md` hiện nằm trên nhánh `origin/docs/DEV-05-pa04-t01-t02-test-plan` (`34fad12`) và `origin/feat/pa04-implementation-and-testing`, chưa có PR merge về `develop` và `T01` vẫn cần Nguyễn Đức Quân phê duyệt chính thức theo sheet `PA04`. | Nguyên / Quân |

---

## 3. Kết luận Review cho `T02`

- **Trạng thái review `T02`:** **Đạt về độ bao phủ và thiết kế ma trận truy vết (`Approve with minor notes`)**.
- **Điều kiện chuyển tiếp:**
  - Danh mục 40 mã ca (`Q01–Q08`, `TR01–TR12`, `VI01–VI08`, `NG01–NG12`), 10 ca đặc tả sâu và ma trận truy vết hai chiều `11 US / 10 BR / 12 NFR` đủ chuẩn để làm baseline cố định cho các gói đặc tả chi tiết **`T10`, `T11`, `T12`, `T13`**.
  - Các lưu ý mức `Minor` (`T02-F01` → `T02-F04`) không làm sai lệch mã ca hay ma trận truy vết, được chuyển trực tiếp sang giai đoạn chi tiết hóa `T10` và `T11`.
  - Việc đóng chính thức cổng `T01–T02` trên bảng theo dõi vẫn cần **Nguyễn Đức Quân** phê duyệt `T01` và merge PR tài liệu vào `develop`.
