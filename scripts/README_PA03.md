# Build và kiểm tra PA03

Nguồn chính: docs/PA03-DesignReport.md; dữ liệu core đọc tĩnh từ SQLAlchemy declarations bằng pa03_schema.py. Bộ nộp trong submissions/PA03 chỉ có một MD và một HTML tên bốn MSSV. HTML nhúng SVG/PNG/CSS/JS, mở offline; không cần nộp tool/proof riêng.

## Công cụ tái tạo

Node24 và Python3.11+; Chrome/Chromium trong profile riêng. Dependency build pin và khóa tại tools/pa03/package-lock.json: Mermaid12.4.1, Playwright1.62.1, marked17.0.5, sharp0.35.5. Đây là tool boundary riêng, không thêm thư viện vẽ vào ứng dụng frontend.

```bash
cd tools/pa03
npm ci --ignore-scripts
npx playwright install chromium
cd ../..
# Nếu dùng Chromium của Playwright thay vì Chrome hệ thống:
export PA03_CHROME=/absolute/path/to/chromium
node scripts/build_pa03.mjs
node scripts/verify_pa03.mjs
node scripts/test_pa03_verifier.mjs
```

Mặc định scripts tìm tools/pa03/node_modules, rồi fallback runtime Codex khi đang author trong môi trường này. Có thể đặt PA03_NODE_MODULES, PA03_MERMAID_BUNDLE, PA03_CHROME, PA03_PYTHON và PA03_PROOF_DIR. Builder từ chối renderer khác phiên bản đã pin. Verifier không phụ thuộc build-metadata.json trong /tmp để xác nhận đầu ra.

Mermaid dùng layered.edgeRouting=straight/lineHops=gap; ERD tương tác dùng grid.placements/curve=linear; sequence.rightAngles=true. Không biến dạng path SVG bằng hậu xử lý. Quy ước và nguồn chuẩn: docs/design/diagram-conventions.md. Nguồn MD chứa frontmatter cấu hình; viewer Markdown bên ngoài cần renderer hỗ trợ cấu hình đó. HTML là bản trực quan offline đã render để nộp.

## Cổng kiểm tra

- Fingerprint đối chiếu canonical report, prototype, dictionary, builder và renderer version; MD phải khớp nguồn sau khi expand dictionary/figures.
- Từng cột core so type/null/default/key; 15 FK đối chiếu parent/child/PK/cardinality/identifying, không chỉ đếm cạnh.
- Mọi bảng và toàn bộ prose MD/HTML khớp; viewer_state và đường owner không vượt Hidden được kiểm; JSON hợp lệ.
- SVG không trùng ID/mất marker,123 connection ở bản hiện tại không có Bézier; số đếm thực tế được ghi từ DOM. Node/marker circles vẫn giữ chuẩn ký hiệu.
- 12 diagram × Esc/Close: SVG và focus đều trở về;6 độ rộng320/375/768/1024/1440/1920;132 case prototype kiểm sau transition;0 requestHTTP và0 console warning/error.
- Negative runner tạo workspace tạm sở hữu riêng, chạy baseline rồi6 lỗi cố ý; chỉ đạt nếu lỗi bị bắt đúng nguyên nhân, khôi phục mỗi fixture trong finally. Không đụng bản nộp thật.

Kết quả trong tasks/pa03-validation.json và tasks/pa03-mutation-validation.json. Proof nội bộ mặc định /tmp/devconnect-pa03-proof. Script PASS không thay cho xem toàn bộ sơ đồ bằng mắt; sau sửa nguồn/prototype/builder phải build lại rồi verify, xem screenshot và một số trang in.

CI kiểm bản đã commit trước, sau đó build/verify lại từ nguồn bằng Chromium riêng và chạy negative tests. Font/browser có thể làm byte SVG/PNG khác giữa máy; CI kiểm provenance/nội dung/semantics/layout, không giả định pixel byte-identical xuyên hệ điều hành. Backend CI có PostgreSQL15 thật và probe200/503; frontend CI lint/typecheck/production build từ npm ci.

Đây là kiểm tra Design Report và các sửa scaffold cụ thể; không chứng minh29 API nghiệp vụ còn lại đã triển khai, có đủ test nghiệp vụ, hoặc đã đạt tải/backup/browser matrix của PA04.
