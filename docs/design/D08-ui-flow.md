# D08 — Thiết kế giao diện và luồng sử dụng

Owner: Trần Lê Đức Việt — 24120245. Reviewer: Trần Văn Nguyên.
Ngày: 05/12/2026. Baseline: `develop@553eff1`.
Trạng thái: **bản nháp sẵn review**; D02/D03 và D10 chưa nghiệm thu, nên các điểm phụ thuộc được ghi ở mục 9. Tài liệu này là thiết kế, không phải bằng chứng màn hình đã được cài đặt.

Đầu vào: [Frontend Specs](../DevConnect-Frontend-Specs.md), [prototype](../prototype/devconnect-prototype.html), [Analysis Report](../DevConnect-AnalysisReport.md) (US-01…US-11, BR, NFR), [ADR-0001](../adr/0001-pa03-baseline-decisions.md), [Kiến trúc D03](../ARCHITECTURE.md) và [System Design §4](../SYSTEM_DESIGN.md).

## 1. Phạm vi và nguyên tắc

- Giao diện chỉ hiển thị và gọi REST `/api/v1`; không kiểm tra quyền thay backend (BR-02, NFR-04). Ẩn nút chỉ để giảm nhầm lẫn; mọi `401/403/404` từ API đều phải có màn hình xử lý.
- Ba kích thước bắt buộc: 375, 768 và 1440 px, không tràn ngang (NFR-08). Riêng khối mã được cuộn ngang.
- Mọi form có label cố định, focus rõ, lỗi đặt gần trường và không mất dữ liệu hợp lệ (NFR-09).
- Nội dung Markdown phải render qua bộ sanitize; bình luận là văn bản thuần (NFR-05).
- Ngoài phạm vi: chat, thông báo, follow user, role Moderator, báo cáo nội dung, refresh token, quản lý tài khoản bởi Admin (ADR-0001, Specs Phụ lục B).

## 2. Bản đồ màn hình (screen map)

```mermaid
flowchart TD
    Home["/ Trang chủ"] --> Search["/search Tìm kiếm + lọc Tag"]
    Home --> Article["/articles/slug Chi tiết bài"]
    Search --> Article
    Home --> TagPage["/tags/slug Bài theo Tag"]
    TagPage --> Article
    Article --> SeriesPublic["/series/slug Chi tiết Series"]
    SeriesPublic --> Article
    Article --> Profile["/users/username Hồ sơ công khai"]
    Home --> Login["/login"]
    Login --> Register["/register"]
    Login -->|"next hợp lệ"| Article
    Home --> Me["/me Hồ sơ cá nhân"]
    Me --> Bookmarks["/me/bookmarks Bài đã lưu"]
    Bookmarks --> Article
    Me --> Dash["/dashboard/articles Quản lý bài"]
    Dash --> Editor["/editor/new, /editor/id"]
    Editor --> Article
    Dash --> SeriesList["/dashboard/series"]
    SeriesList --> SeriesEditor["/dashboard/series/id"]
    Me --> AdminArticles["/admin/articles Kiểm duyệt (Admin)"]
    AdminArticles --> AdminTags["/admin/tags Quản lý Tag (Admin)"]
```

### 2.1. Route, quyền và API

| ID | Route | Actor | US | API chính (D10/SYSTEM_DESIGN) |
|---|---|---|---|---|
| UI-01 | `/` | Khách, User | US-01, 02 | `GET /articles`, `GET /tags`, `GET /series` |
| UI-02 | `/search?q&tag&page` | Khách, User | US-02 | `GET /articles?q&tag&page&page_size` |
| UI-03 | `/articles/[slug]` | Khách, User, Owner | US-01, 03, 04, 05, 08 | `GET /articles/{slug}`, comments, vote, bookmark |
| UI-04 | `/login` | Khách | US-11 | `POST /auth/login` |
| UI-05 | `/register` | Khách | US-11 | `POST /auth/register` |
| UI-06 | `/users/[username]` | Khách, User | US-01 | cần API hồ sơ công khai (xem mục 9, Q4) |
| UI-07 | `/me` | User | US-11 | `GET/PATCH /users/me` |
| UI-08 | `/me/bookmarks` | User | US-03 | `GET /me/bookmarks`, `POST /articles/{id}/bookmark` |
| UI-09 | `/dashboard/articles` | User (tác giả) | US-07 | `GET /me/articles`, `PUT/DELETE /articles/{id}` |
| UI-10 | `/editor/new`, `/editor/[id]` | Owner | US-06, 07 | `POST/PUT /articles`, `POST /uploads/images`, `GET /tags` |
| UI-11 | `/dashboard/series` | Owner | US-08 | `GET /series?scope=mine` |
| UI-12 | `/dashboard/series/[id]` | Owner | US-08 | `POST/PUT/DELETE /series` |
| UI-13 | `/series/[slug]` | Khách, User | US-08 | `GET /series/{slug}` |
| UI-14 | `/admin/articles` | Admin | US-09 | `GET /admin/articles`, `PATCH /admin/articles/{id}/moderation` |
| UI-15 | `/admin/tags` | Admin | US-10 | `GET /tags`, `POST/PUT/DELETE /admin/tags` |
| UI-16 | Trạng thái hệ thống | Tất cả | — | mã `401/403/404/500`, offline |

Khách bấm Vote, Bookmark hoặc Bình luận được chuyển tới `/login?next=<url hiện tại>`. Sau đăng nhập chỉ chấp nhận `next` là đường dẫn nội bộ bắt đầu bằng `/` (chống open redirect).

## 3. Luồng sử dụng

### 3.1. Khách tìm và đọc bài (US-01, US-02)

```mermaid
flowchart LR
    A["Trang chủ"] -->|"Nhập từ khóa"| B["Search: q + page=1"]
    B -->|"Chọn Tag"| C["Search: q + tag, page=1"]
    C -->|"Mở bài"| D["Chi tiết bài"]
    D -->|"Quay lại"| C
    C -->|"Không có kết quả"| E["Empty: xóa từ khóa hoặc Tag"]
    C -->|"API lỗi"| F["Error: nút Thử lại"]
```

- Từ khóa, Tag và trang nằm trên URL; Back giữ nguyên bộ lọc. Đổi từ khóa/Tag thì `page=1`.
- `page_size` mặc định 10; không để người dùng đặt quá 50 (NFR-02).

### 3.2. Thành viên tương tác (US-03, 04, 05, 11)

```mermaid
sequenceDiagram
    autonumber
    actor K as Khách
    participant UI as Trang bài
    participant L as /login
    participant API as REST API
    K->>UI: Bấm Bookmark
    UI->>L: Chuyển tới /login?next=/articles/slug
    L->>API: POST /auth/login
    API-->>L: 200 token
    L->>UI: Quay lại đúng bài
    UI->>API: POST /articles/id/bookmark {saved:true}
    API-->>UI: 200 {saved:true}
    UI->>API: POST /articles/id/vote {value:1}
    API-->>UI: 200 {user_vote, vote_score}
    UI->>API: POST /articles/id/comments {content, parent_id}
    API-->>UI: 201 hoặc 400/422, giữ nội dung đang soạn
```

Quy ước UI bắt buộc theo ADR-0001:

| Thao tác | Gửi lên API | Ghi chú giao diện |
|---|---|---|
| Upvote khi chưa vote | `value=1` | Highlight nút, cập nhật điểm từ response |
| Bấm lại đúng lựa chọn đang chọn | `value=0` | UI tự đổi thành hủy; server coi `value` là trạng thái đích (D01-07) |
| Đổi sang Downvote | `value=-1` | Điểm lấy từ `vote_score` trả về, không tự cộng trừ |
| Lưu / bỏ lưu | `saved=true/false` | Nút phản ánh `saved` trong response (D01-08) |
| Trả lời bình luận | `parent_id` = bình luận gốc | Không hiện nút Trả lời ở reply cấp 2 (BR-06) |
| Xóa bình luận | `DELETE /comments/{id}` | Hiển thị nhãn **Bình luận đã bị xóa**, giữ reply (D01-03) |

### 3.3. Tác giả viết và xuất bản (US-06, US-07)

```mermaid
flowchart TD
    D["Dashboard"] -->|"Viết bài mới"| E["Editor /editor/new"]
    E -->|"Chèn ảnh"| U{"Upload hợp lệ?"}
    U -->|"Có"| E
    U -->|"Sai loại / quá 5 MB"| UE["Lỗi ngay tại editor"]
    UE --> E
    E -->|"Lưu nháp"| S["POST/PUT status=DRAFT"]
    S --> D
    E -->|"Xuất bản"| V{"Có tiêu đề + nội dung?"}
    V -->|"Không"| VE["Focus field lỗi đầu tiên"]
    VE --> E
    V -->|"Có"| P["PUT status=PUBLISHED"]
    P --> A["Chi tiết bài"]
    E -->|"Rời trang khi chưa lưu"| X["Dialog thay đổi chưa lưu"]
    E -->|"401 khi lưu"| R["Đăng nhập lại, giữ nội dung phía client"]
```

### 3.4. Quản lý Series (US-08)

```mermaid
flowchart LR
    L["Series của tôi"] --> C["Tạo Series"]
    C --> M["Chọn bài Published của tôi"]
    M --> O["Sắp xếp: kéo thả hoặc Lên/Xuống"]
    O --> S["Lưu: PUT /series/id"]
    S --> D["Series công khai"]
    D --> N["Bài trước / Bài sau trên trang bài"]
```

### 3.5. Admin kiểm duyệt và quản lý Tag (US-09, US-10)

```mermaid
flowchart TD
    A["Admin Articles: PUBLISHED / HIDDEN"] --> H["Dialog Ẩn: bắt buộc lý do"]
    A --> X["Dialog Xóa: cảnh báo mạnh, nhập xác nhận"]
    H --> R["Cập nhật dòng + toast"]
    X --> R
    A -->|"409 ARTICLE_STATE_CHANGED"| T["Tải lại trạng thái hiện tại"]
    A --> TG["Admin Tags"]
    TG --> TC["Tạo / Sửa Tag + xem trước chip"]
    TC -->|"Trùng tên"| TD["Lỗi inline"]
    TG --> TX["Xóa Tag: cho biết số bài bị gỡ liên kết"]
```

Admin Panel không bao giờ hiển thị Draft của người khác (D01-01); bộ lọc trạng thái chỉ có Published và Hidden.

## 4. Trạng thái bắt buộc cho từng màn hình

| Màn hình | Loading | Empty | Error / quyền | Trạng thái khác |
|---|---|---|---|---|
| Trang chủ, Search | 5 card skeleton | "Không tìm thấy bài viết phù hợp với từ khóa và Tag hiện tại." | Thử lại | Filtered, trang vượt phạm vi (danh sách rỗng, về trang 1) |
| Chi tiết bài | Skeleton tiêu đề + nội dung | — | 404 cho Draft/Hidden/Deleted (không lộ tiêu đề) | Guest, Authenticated, Owner, In Series |
| Login / Register | Nút loading, chống gửi lặp | — | Sai thông tin: một lỗi chung (401); email trùng: lỗi dưới trường | Thành công, `next` không hợp lệ về `/` |
| Hồ sơ `/me` | Skeleton form | — | Lỗi giữ dữ liệu đã nhập | Edit, Saving; không có control đổi role (BR-01) |
| Bookmarks | Skeleton | "Bạn chưa lưu bài viết nào" + nút Khám phá | 401 chuyển login | Bài mất quyền hiển thị: "Bài viết không còn khả dụng", chỉ có Bỏ lưu |
| Dashboard | Skeleton bảng | Hướng dẫn viết bài đầu tiên | 401/403 | Tab Tất cả/Published/Draft; dialog Xóa và Đưa về Draft |
| Editor | — | — | Lỗi validation, upload, mất mạng | New, Edit Draft, Saving, Saved, Unsaved |
| Series List/Editor | Skeleton | Hướng dẫn tạo Series đầu tiên | 403/422 membership | Create, Reorder, Success |
| Series Detail | Skeleton | 404 nếu không còn bài public | — | Không có Bài trước/sau thì disabled |
| Admin Articles | Skeleton bảng | Không có bài cần kiểm duyệt | 403 → trang Không đủ quyền; 409 tải lại | Confirm Hide, Confirm Delete |
| Admin Tags | Skeleton | Chưa có Tag | 409 trùng tên (inline) | Create, Edit, Confirm Delete |
| Hệ thống | — | — | 401, 403, 404, 500 (kèm request ID nếu có), Offline | — |

## 5. Bố cục responsive

| Thành phần | 1440 px | 768 px | 375 px |
|---|---|---|---|
| Header | 64 px, search giữa, Đăng nhập/Đăng ký hoặc avatar menu | Top bar + menu | 56 px, icon search/menu, drawer phải |
| Danh sách bài | Card ngang, lưới 8/4 | Card dọc 2 cột | Card dọc 1 cột, Tag cuộn ngang |
| Chi tiết bài | Nội dung ≤ 760 px + rail sticky (Vote, Bookmark, TOC/Series) | Rail thành thanh dưới metadata | Action bar dưới metadata, TOC dạng accordion |
| Editor | ByteMD chia đôi 50/50 | Tab Viết/Xem trước | Một tab một lúc, action bar sticky đáy, không che vùng nhập |
| Dashboard/Admin | Sidebar + bảng | Sidebar thành drawer | Bảng thành card list, thao tác trong menu "⋯" |
| Dialog | 480–640 px | 480–640 px | Bottom sheet hoặc cách mép 16 px |
| Code block | Cuộn ngang riêng | Cuộn ngang riêng | Cuộn ngang riêng |

## 6. Thành phần dùng lại

`Button` (Primary/Secondary/Ghost/Danger/Link), `Input`/`Textarea`/`SearchInput`/`TagMultiSelect`/`FileUpload`, `ArticleCard` (Vertical/Horizontal), `ArticleStatusBadge` (Bản nháp, Đã xuất bản, Đã ẩn: có chữ, không chỉ màu), `VoteControl`, `BookmarkButton`, `SeriesNavigation`, `CommentThread`/`CommentComposer` (bộ đếm tối đa 2.000 ký tự), `Dialog` (xóa, ẩn, đưa về Draft, thay đổi chưa lưu), `Toast`, `InlineAlert`, `EmptyState`, `Skeleton`, `Pagination`, `DataTable`/`MobileCardRow`.

Token màu theo Specs mục 4: nền `#FFFFFF`/`#F7FBFE`, chủ đạo `brand.blue.600 #0B8ACB`, chữ `#0F2948`, font Inter và JetBrains Mono. Ánh xạ sang Tailwind semantic class (`bg-primary`, `text-secondary`, `border-default`, …) thay vì dùng tên màu trực tiếp.

## 7. Khả năng tiếp cận và an toàn nội dung

- Tương phản chữ thường ≥ 4.5:1; focus ring nhìn thấy trên mọi control; thứ tự Tab theo thị giác; touch target ≥ 44×44 px trên mobile.
- Dialog giữ focus bên trong và trả focus về nút gọi khi đóng. Icon button có `aria-label`.
- Sắp xếp Series có phương án bàn phím `Di chuyển lên/xuống` thay kéo thả.
- Lỗi form liên kết với trường bằng `aria-describedby`; không chỉ dùng màu.
- Tôn trọng `prefers-reduced-motion`.
- Markdown render qua allowlist sanitize; không dùng `dangerouslySetInnerHTML` với chuỗi chưa sanitize; ảnh upload chỉ PNG/JPEG/WebP ≤ 5 MB và kiểm tra ngay ở client trước khi gửi (backend vẫn kiểm tra lại).

## 8. Truy vết yêu cầu

| US | Màn hình | BR / NFR chính |
|---|---|---|
| US-01 | UI-01, 03, 06 | BR-03, BR-07, NFR-01/05/08 |
| US-02 | UI-01, 02 | BR-07, NFR-01/02/08 |
| US-03 | UI-03, 08 | BR-05, NFR-04 |
| US-04 | UI-03 | BR-05, BR-09 |
| US-05 | UI-03 | BR-06, NFR-05/09 |
| US-06 | UI-10 | BR-04, NFR-05/08/09 |
| US-07 | UI-09, 10 | BR-02/03/04/07, NFR-09 |
| US-08 | UI-11, 12, 13 | BR-08, NFR-09 |
| US-09 | UI-14 | BR-07, NFR-11/12 |
| US-10 | UI-15 | BR-10, NFR-09 |
| US-11 | UI-04, 05, 07 | BR-01, NFR-03/04 |

## 9. Điểm lệch và câu hỏi cần chốt

| ID | Vấn đề | Đề xuất của D08 | Người xác nhận |
|---|---|---|---|
| Q1 | Prototype `devconnect-prototype.html` dùng palette xanh lá, còn Specs và Analysis Report dùng xanh dương | Lấy Specs (xanh dương) làm chuẩn; prototype chỉ dùng để tham khảo bố cục | Nguyên |
| Q2 | Specs ghi "Bình luận này đã được xóa", ADR D01-03 ghi "Bình luận đã bị xóa" | Dùng câu của ADR | Nguyên |
| Q3 | Specs UI-15 hiển thị cột "Số bài" cho Tag, nhưng D10 P04 chỉ cho `usage_count` trong phạm vi Published còn sống và không lộ Draft | Cột "Số bài" chỉ lấy từ số liệu Admin theo D10; nếu D10 chưa chốt thì ẩn cột | Trường, Quân |
| Q4 | Chưa có endpoint hồ sơ công khai `/users/[username]` trong inventory API | Cần Trường/Quân bổ sung hoặc bỏ UI-06 khỏi phạm vi 1.0 | Quân |
| Q5 | Upload ảnh (U01) bị chặn bởi P07 (quyền đọc ảnh Draft) | Editor chỉ thiết kế nút upload và các lỗi 413/415/422; luồng hiển thị ảnh chờ P07 | Quân, Trường |
| Q6 | Xem trước Draft: Specs nói xem từ editor/dashboard; D10 A02 cho owner đọc Draft qua `/articles/{slug}` | Dùng preview trong editor; nút "Xem trước" ở Dashboard mở `/articles/{slug}` với token owner | Trường |
| Q7 | Admin xóa bài: ADR chọn soft delete, UI-14 cần dialog nguy hiểm | Dialog Xóa dùng văn bản "ẩn vĩnh viễn khỏi hệ thống công khai" và yêu cầu xác nhận | Quân |

## 10. Checklist hoàn tất D08

- [x] Screen map 16 nhóm màn hình, route, quyền và API tương ứng.
- [x] Luồng A–E bao phủ US-01…US-11.
- [x] Ma trận trạng thái loading/empty/error/quyền cho mọi màn hình.
- [x] Bố cục 375/768/1440 px.
- [x] Quy ước vote `0`, bookmark `saved`, bình luận 2 cấp theo ADR-0001.
- [x] Accessibility và an toàn nội dung.
- [x] Truy vết US/BR/NFR; điểm lệch Q1–Q7 được nêu rõ.
- [ ] Nguyên review và duyệt; lưu link minh chứng vào workbook PA03.

## Changes

- 05/12/2026: tạo bản đặc tả D08 từ Frontend Specs, prototype, ADR-0001 và D10 draft.
