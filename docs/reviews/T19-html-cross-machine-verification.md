# Biên bản Kiểm tra Hiển thị Bộ Báo cáo PA04 trên Máy Khác (`T19`)

- **Người thực hiện (Owner `T19`):** Trần Lê Đức Việt (`24120245`, GitHub `dviet193`)
- **Người rà soát (Reviewer `T19`):** Trần Văn Nguyên (`24120205`, GitHub `vannguyn`)
- **Ngày kiểm tra:** 11/12/2026
- **Tiêu chí nghiệm thu (`Phân công PA04.xlsx` · `T19`):** *"HTML hiển thị đúng nội dung MD, mục lục, bảng test, ảnh/log và link evidence. Mở kiểm tra trên máy khác."*
- **Phiên bản gói nộp được kiểm tra:** Nhánh `origin/feat/pa04-implementation-and-testing` tại commit `432a80c` *(ứng viên nộp sau khi đồng bộ dữ liệu `1269203`, `code_diff_sha256: c2d97a497362`)*.

---

## 1. Môi trường Kiểm tra Độc lập (Máy thứ 2 — Khác máy tổng hợp `T18`)

- **Hệ điều hành:** Windows (máy cá nhân của Trần Lê Đức Việt, chạy từ worktree tách biệt ngoài thư mục build gốc).
- **Công cụ kiểm tra:**
  - `Python 3.13.7` (chạy trực tiếp `scripts/verify_pa04.py` và script đối chiếu băm SHA-256 / anchor / tài nguyên mạng)
  - `Node v24.14.0`
  - `Google Chrome 159.0.8154.58` (mở trực tiếp bằng giao thức `file://` qua `--headless --disable-gpu --dump-dom`)
  - `Microsoft Edge 158.0.4370.61` (mở trực tiếp bằng giao thức `file://` qua `--headless --disable-gpu --dump-dom`)

---

## 2. Kết quả Chạy Kiểm định Tự động (`scripts/verify_pa04.py`)

Chạy trực tiếp trên worktree checkout `origin/feat/pa04-implementation-and-testing@432a80c` tại máy Việt:

```text
PA04 Verification PASSED: 38/40 Đạt, 2/40 Bị chặn (Q08, VI04), 10/10 deep specs, 11/11 US, 10/10 BR, 12/12 NFR, 7/7 SHA-256 matched images, 8 valid anchors, commit 1269203 (c2d97a497362), 0 leaked secrets.
EXIT:0
```

---

## 3. Kiểm tra Chi tiết Bản Markdown & Bản HTML Offline

| Hạng mục kiểm tra | Kết quả thực tế đo được | Trạng thái |
|---|---|---|
| **Cặp tệp gói nộp** | • `submissions/PA04/24120218_24120486_24120245_24120205.md`: **`49.256` bytes** (`sha256: 5a460afcb7fc6e097f10c72347b9e49480ac1523da1ce951add36718bad44887`)<br>• `submissions/PA04/24120218_24120486_24120245_24120205.html`: **`1.313.998` bytes** (`sha256: e61513ca3155a04ead5cd854244cd0c3fb559525de79d3f46903f3710fe71041`) | Đạt |
| **Tính tự chứa hoàn toàn (0 tài nguyên mạng ngoài)** | Số thẻ `<script>`, `<link>`, `<img>` trỏ tới `http://` hoặc `https://` trong file HTML: **`0`** | Đạt |
| **Kiểm tra mục lục & liên kết neo (Anchor)** | Tổng số liên kết neo nội bộ `href="#..."`: **`8`** duy nhất; số neo thiếu đích `id="..."` trong DOM: **`0`** | Đạt |
| **Đối chiếu 7/7 ảnh nhúng `data:image/png;base64`** | Cả `7/7` ảnh giải mã base64 hợp lệ và khớp chính xác SHA-256 với 7 tệp PNG trên đĩa trong `tasks/pa04-evidence/t15/`:<br>1. `ui-home-1440.png` (`215.423` bytes, `e7e6857916d71208...`)<br>2. `ui-home-768.png` (`169.848` bytes, `fe6e3864c44e8655...`)<br>3. `ui-home-375.png` (`111.926` bytes, `f967c1e65899e5a1...`)<br>4. `ui-article-1440.png` (`113.961` bytes, `8c3e7033fac841b4...`)<br>5. `ui-article-768.png` (`104.406` bytes, `b7e4dce487a30796...`)<br>6. `ui-article-375.png` (`62.064` bytes, `08aac244552feb58...`)<br>7. `ui-admin-articles-1440.png` (`144.859` bytes, `03b4a027d3d9fe13...`) | Đạt |
| **Mở hiển thị offline trên Google Chrome `159.0.8154.58`** | `exit code = 0`; DOM dựng đầy đủ `dom_len = 1.308.759` ký tự; `<h1>DevConnect — Báo cáo Kiểm thử & Nghiệm thu PA04</h1>`; `7` thẻ `<img>`; `14` bảng `<table>`; `8` liên kết mục lục | Đạt |
| **Mở hiển thị offline trên Microsoft Edge `158.0.4370.61`** | `exit code = 0`; DOM dựng đầy đủ `dom_len = 1.308.759` ký tự; `<h1>DevConnect — Báo cáo Kiểm thử & Nghiệm thu PA04</h1>`; `7` thẻ `<img>`; `14` bảng `<table>`; `8` liên kết mục lục | Đạt |

---

## 4. Lưu ý Hậu kiểm trước Giờ Nộp Cuối (`T20`)

- Tại thời điểm kiểm tra (`432a80c`), bản HTML đã đạt toàn bộ tiêu chí kỹ thuật hiển thị độc lập trên máy khác.
- Tuy nhiên, theo biên bản tiền kiểm `T20` (`docs/reviews/T20-pa04-submission-review.md`), nhóm vẫn phải xử lý các điểm chặn trước khi nộp LMS: bổ sung **Bảng thành viên & `% đóng góp thực tế`** (`T20-B01`), chốt **Known Limitation `VI04`** (`T20-B04`) và cập nhật **`Q08` trên clean commit (`git_dirty=false`) có CI xanh** (`T20-B02`, `T20-B03`).
- Ngay sau khi Nguyên/Quân cập nhật Markdown và chạy lại `scripts/build_pa04.py` ở bản commit cuối cùng, Owner `T19` (Trần Lê Đức Việt) sẽ tái xác minh lại một lần nữa để chốt gói nộp cuối cho Quân.
