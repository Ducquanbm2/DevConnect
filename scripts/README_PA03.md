# Build và kiểm tra bộ nộp PA03

Nguồn nội dung: `docs/PA03-DesignReport.md`. Dữ liệu core được `pa03_schema.py` đọc tĩnh từ AST model/mixin; không import hoặc chạy backend. Marker từ điển/ảnh được thay khi build.

Đầu ra trong `submissions/PA03` chỉ có đúng hai file cùng stem `24120218_24120486_24120245_24120205` với đuôi `.md` và `.html`. Markdown giữ Mermaid source và ảnh nhúng; HTML dùng SVG đã render và ảnh nhúng, không phụ thuộc CDN khi mở. Không cần nộp thư mục scripts/tasks hoặc ảnh proof riêng.

## Công cụ

- Python3 standard library cho schema extractor.
- Node.js và packages `marked`, `playwright`, `sharp` từ runtime đã cấu hình; Chrome/Chromium riêng cho build/test, profile tạm không dùng phiên đăng nhập cá nhân.
- Mermaid 10.9.3, bundle `mermaid/dist/mermaid.min.js`, chỉ dùng lúc build.

Trong môi trường hiện tại, các đường dẫn runtime mặc định đã được cấu hình trong hai script. Trên môi trường khác, thiết lập:

```bash
export PA03_NODE_MODULES=/absolute/path/to/node_modules
export PA03_MERMAID_BUNDLE=/absolute/path/to/mermaid/dist/mermaid.min.js
export PA03_CHROME=/absolute/path/to/chrome
export PA03_PYTHON=python3
export PA03_PROOF_DIR=/tmp/devconnect-pa03-proof
node scripts/build_pa03.mjs
node scripts/verify_pa03.mjs
```

Cài các công cụ build trong thư mục riêng nếu cần; không đưa node_modules vào Git. Để lấy đúng bundle Mermaid: `npm install --prefix /tmp/devconnect-pa3-tools --no-audit --no-fund mermaid@10.9.3`.

## Phạm vi verification

Verifier đối chiếu 9 bảng/62 cột/13 FK với model, 10 bảng/15 FK thiết kế đích, 30 operation, 12 sơ đồ, 7 ảnh, MSSV/tỷ lệ, JSON, anchor, unique DOM IDs, image decode, offline network, console và layout 1440/768/375. Có kiểm nút phóng to/đóng sơ đồ. Kết quả máy lưu `tasks/pa03-validation.json`; screenshot và SVG nội bộ nằm ở proof dir.

Sau khi sửa nội dung hoặc prototype, build lại rồi verify. Xem trực tiếp screenshot trước khi bàn giao; script pass không thay kiểm tra nội dung và bố cục bằng mắt. Nếu chỉ sửa tài liệu lịch sử ngoài bộ nộp, không cần render lại artifact không đổi.

Đây là kiểm tra artifact Design Report, không phải bằng chứng các API nghiệp vụ, PostgreSQL/Compose hoặc hiệu năng của ứng dụng đã được triển khai/đạt NFR.
