# Biên bản Review T13 — Bộ 12 ca kiểm thử Tương tác (`NG01`–`NG12`)

- **Người review:** Trần Nhật Trường (`24120486`, GitHub `TNTruong196`)
- **Ngày review:** 10/12/2026
- **Gói được review:** `T13` — *Soạn 12 case tương tác (`NG01–NG12`, 3 đặc tả sâu `NG02, NG06, NG11`)* (Owner: Trần Văn Nguyên · `24120205`)
- **Nguồn đối chiếu:**
  - `origin/feat/pa04-implementation-and-testing:docs/testing/T13-interaction-cases.md` (`432a80c`)
  - `origin/feat/pa04-implementation-and-testing:tasks/pa04-evidence/t14/results.json` (`run_id=t14-20261210T023709Z-2954c1`)
  - `origin/feat/pa04-implementation-and-testing:tasks/pa04-evidence/t15/results.json` (`run_id=t15-20261210T023921Z-0d4809`, mục `NG09_UI`)
  - `docs/PA04-BaoCao-T01-T02.md`, `docs/adr/0001-pa03-baseline-decisions.md` (`D01-03`, `D01-07`, `D01-08`), `docs/DevConnect-AnalysisReport.md` (`US-03/04/05`, `BR-05/06/07/09`).

---

## 1. Kết quả kiểm tra cấu trúc & đối chiếu số liệu

| Hạng mục kiểm tra | Yêu cầu (`T02` / Mẫu PA04) | Thực tế trong `T13-interaction-cases.md` | Kết luận |
|---|---|---|---|
| Số lượng ca kiểm thử | 12 ca (`NG01–NG12`) | Đủ **12/12 ca** (`NG01–NG12`) | Đạt |
| Ca đặc tả sâu 6 trường (`★`) | 3 ca: `NG02`, `NG06`, `NG11` | Đủ **3/3 ca** với đủ 6 trường (`Context`, `Input`, `Expected Output`, `Steps`, `Actual Output`, `Result`) | Đạt |
| Bám sát quy tắc nghiệp vụ | `BR-05` (duy nhất vote/bookmark), `BR-06` (2 cấp + logical delete), `BR-07` (chặn bài không public), `BR-09` (tổng điểm vote) | Bao phủ đầy đủ cả happy path, edge cases và concurrency (`NG02` ThreadPool, `NG06` xóa dòng DB khi `value=0`, `NG11` `400` cấp 3, `NG12` logical delete) | Đạt |
| Độ khớp số liệu với JSON evidence | Khớp 1-1 với `t14/results.json` | Kiểm tra 12/12 ca (`NG01–NG12`): timestamp, `run_id`, status code và giá trị DB khớp **100%** với `t14/results.json` | Đạt |
| Độ khớp với ADR-0001 | `D01-03`, `D01-07`, `D01-08` | Khớp hoàn toàn (vote `0` hủy, gửi lặp idempotent; bookmark `saved: bool` idempotent; bài ẩn trả `article: null` vẫn bỏ lưu được) | Đạt |

---

## 2. Phát hiện chi tiết (Findings)

| Mã | Mức độ | Vị trí | Phát hiện & Đề xuất cải thiện | Owner |
|---|---|---|---|---|
| **T13-F01** | Minor | `NG09` / `t15/results.json` (`NG09_UI`) | Trong `tasks/pa04-evidence/t15/results.json`, mục `NG09_UI` có `result: "Đạt"` nhưng trường `details` đang là `{}` (rỗng), trong khi `T13-interaction-cases.md` trích dẫn *"giữ nguyên nội dung 2.001 ký tự"*. Đề xuất ghi rõ các trường `retained_length`, `inline_error_visible` vào `NG09_UI.details` khi chạy lại runner để JSON tự chứng minh được con số này. | Nguyên |
| **T13-F02** | Minor | `NG09` (chống XSS trên UI bình luận) | `NG09` kiểm tra tạo bình luận chứa `<script>alert('xss')</script>` ở API (`created=201`) và kiểm tra giữ text ở `NG09_UI`. Đề xuất bổ sung assertion DOM cụ thể (`script_nodes == 0`, text hiển thị escaped) trong `NG09_UI` để tăng bằng chứng trực tiếp cho `NFR-05` tại luồng bình luận. | Nguyên |
| **T13-F03** | Process | Nguồn gốc lần chạy (`commit 1269203`, `git_dirty=true`) | Toàn bộ kết quả thực thi trong `T13` đang gắn `commit 1269203` với `git_dirty=true` (`code_diff_sha256=c2d97a497362`) trên nhánh chưa merge `feat/pa04-implementation-and-testing`. Cần tái chạy/xác nhận lại trên clean commit sau khi PR được merge/CI xanh trước khi chốt `T18`/`T20`. | Nguyên / Quân |

---

## 3. Kết luận Review cho `T13`

- **Trạng thái review thiết kế ca kiểm thử `T13`:** **Đạt (`Approve with minor notes`)**.
- Bộ 12 ca `NG01–NG12` và 3 ca đặc tả sâu `NG02 ★`, `NG06 ★`, `NG11 ★` đầy đủ trường theo mẫu PA04, khớp 100% ma trận `T02` và bằng chứng API trong `t14/results.json`.
- Các điểm `T13-F01` và `T13-F02` là cải thiện chất lượng minh chứng mức `Minor`; điểm `T13-F03` cần xử lý đồng bộ khi nhóm chạy lại trên clean commit cho cổng `T09`/`T20`.
