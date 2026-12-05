# D08 — Thiết kế giao diện và luồng sử dụng

Owner: Trần Lê Đức Việt — 24120245. Reviewer: Trần Văn Nguyên.
Ngày: 05/12/2026. Baseline: `develop@553eff1`.
Trạng thái: **bản nháp kỹ thuật sẵn review**; D02/D03 và D10 chưa nghiệm thu chính thức nên các điểm phụ thuộc được ghi rõ ở Mục 9. Tài liệu này và bản mẫu tương tác đi kèm [D08-ui-prototype.html](D08-ui-prototype.html) là **thiết kế mục tiêu** phục vụ tổng hợp PA03 (D12) và triển khai PA04 (`T06`, `T08`), không phải bằng chứng màn hình Next.js đã được cài đặt (`frontend/` hiện mới có khung trang chủ tĩnh, Axios client và kiểu dữ liệu cơ sở).

Đầu vào: [Frontend Specs](../DevConnect-Frontend-Specs.md), [Prototype PA02](../prototype/devconnect-prototype.html), [Analysis Report](../DevConnect-AnalysisReport.md) (US-01…US-11, BR, NFR), [ADR-0001](../adr/0001-pa03-baseline-decisions.md), Mô hình quan niệm D02 & Hợp đồng tương tác D09 ([Design Report](../DevConnect-DesignReport.md)), [Kiến trúc D03](../ARCHITECTURE.md) và [System Design §4](../SYSTEM_DESIGN.md).

## 1. Phạm vi, nguyên tắc và đối chiếu kế thừa Prototype PA02

- Giao diện chỉ hiển thị và gọi REST `/api/v1`; không kiểm tra quyền thay backend (`BR-02`, `NFR-04`). Ẩn nút chỉ để giảm nhầm lẫn; mọi mã `401/403/404` từ API đều phải có màn hình xử lý rõ ràng.
- Ba kích thước bắt buộc: `375 px`, `768 px` và `1440 px`, không tràn ngang (`NFR-08`). Riêng khối mã nguồn (`<pre><code>`) được cuộn ngang độc lập.
- Mọi form có `<label>` cố định, focus rõ, lỗi đặt gần trường và không mất dữ liệu hợp lệ (`NFR-09`).
- Nội dung Markdown ở cả trang đọc và khung xem trước của trình soạn thảo phải render qua cùng bộ lọc sanitize allowlist; bình luận là văn bản thuần (`NFR-05`).
- **Ngoài phạm vi v1.0:** chat, thông báo, follow user, role Moderator, báo cáo nội dung, refresh token, lọc theo thời gian đọc, quản lý tài khoản bởi Admin ([ADR-0001](../adr/0001-pa03-baseline-decisions.md), [Frontend Specs](../DevConnect-Frontend-Specs.md) Phụ lục B).

### 1.1. Đối chiếu và chuẩn hóa từ Prototype PA02

| Hạng mục | Hiện trạng ở Prototype PA02 (`docs/images/*.png` & `devconnect-prototype.html`) | Chuẩn hóa trong D08 & [D08-ui-prototype.html](D08-ui-prototype.html) |
|---|---|---|
| Bảng màu & nền tảng thị giác | Ảnh PA02 dùng nền trắng + xanh dương, nhưng `devconnect-prototype.html` dùng tông xanh lá thử nghiệm. | Thống nhất hệ màu **White-First + Xanh dương** (`#FFFFFF`, `#F7FBFE`, `#0B8ACB`, `#0F2948`) theo `Frontend Specs` §4. |
| Chi tiết ngoài phạm vi | `devconnect-prototype.html` có nút `Theo dõi` tác giả và mục `Người dùng` trên sidebar Admin; `search.png` có lọc "Thời gian đọc" và số bài cạnh Tag công khai. | Gỡ bỏ `Theo dõi`, `Admin Người dùng`, lọc thời gian đọc và số bài trên chip Tag công khai (tránh đếm lẫn `DRAFT` theo D10 `G01`). |
| Đánh giá bài viết (`article.png`) | Ảnh PA02 mới hiển thị nút `↑ Hữu ích`, thiếu nút Downvote. | Hiển thị đầy đủ **Upvote (`+1`)**, **Điểm tổng (`vote_score`)** và **Downvote (`-1`)**; bấm lại lựa chọn đang active gửi `value = 0` để hủy phiếu (`D01-07`). |
| Các phân hệ chưa có màn hình mẫu ở PA02 | PA02 mới có 4 ảnh (`Home`, `Search`, `Article`, `Dashboard`). | Bổ sung đầy đủ đặc tả và bản mẫu tương tác [D08-ui-prototype.html](D08-ui-prototype.html) cho **Auth/Hồ sơ/Bookmarks**, **ByteMD Editor**, **Series**, **Admin Moderation & Tags**, kèm thanh chuyển đổi trực tiếp `1440 / 768 / 375 px` và `Default / Loading / Empty / Error`. |

## 2. Bản đồ màn hình (Screen Map)

```mermaid
flowchart TD
    subgraph Public["Khu vực Công khai (Khách & User)"]
        Home["UI-01 / Trang chủ"] --> Search["UI-02 /search Tìm kiếm + lọc Tag"]
        Home --> Article["UI-03 /articles/[slug] Chi tiết bài"]
        Search --> Article
        Home --> TagPage["UI-02b /tags/[slug] Bài theo Tag"]
        TagPage --> Article
        Article <--> SeriesPublic["UI-13 /series/[slug] Chi tiết Series"]
        Article --> Profile["UI-06 /users/[username] Hồ sơ công khai"]
    end

    subgraph Auth["Khu vực Xác thực (US-11)"]
        Login["UI-04 /login?next=..."] <--> Register["UI-05 /register"]
    end

    subgraph MemberAuthor["Khu vực Thành viên & Tác giả (JWT)"]
        Me["UI-07 /me Hồ sơ cá nhân"] --> Bookmarks["UI-08 /me/bookmarks Bài đã lưu"]
        Me --> Dash["UI-09 /dashboard/articles Quản lý bài"]
        Dash --> Editor["UI-10 /editor/new · /editor/[id]"]
        Dash --> SeriesList["UI-11 /dashboard/series"]
        SeriesList --> SeriesEditor["UI-12 /dashboard/series/[id]"]
    end

    subgraph AdminZone["Khu vực Quản trị (Role = ADMIN)"]
        AdminArticles["UI-14 /admin/articles Kiểm duyệt"] <--> AdminTags["UI-15 /admin/tags Quản lý Tag"]
    end

    Sys["UI-16 Trạng thái hệ thống: 401 · 403 · 404 · 500 · Offline"]

    Home --> Login
    Article -.->|"Khách bấm Vote / Lưu / Bình luận"| Login
    Login -->|"next nội bộ hợp lệ"| Article
    Home --> Me
    Bookmarks --> Article
    Editor -->|"Xuất bản"| Article
    SeriesEditor --> SeriesPublic
    Me -->|"Nếu role = ADMIN"| AdminArticles
    AdminArticles -->|"Mở bài kiểm duyệt"| Article
    Article -.->|"Draft người khác / Hidden / Đã xóa"| Sys
    AdminArticles -.->|"User thường truy cập"| Sys
```

### 2.1. Route, quyền và API

| ID | Route | Actor | US | API chính (D09 / D10 / SYSTEM_DESIGN) |
|---|---|---|---|---|
| `UI-01` | `/` | Khách, User | US-01, 02 | `GET /articles`, `GET /tags`, `GET /series` |
| `UI-02` | `/search?q=&tag=&page=`, `/tags/[slug]` | Khách, User | US-02 | `GET /articles?q=&tag=&page=&page_size=`, `GET /tags` |
| `UI-03` | `/articles/[slug]` | Khách, User, Owner, Admin (bài `PUBLISHED` bị `HIDDEN`) | US-01, 03, 04, 05, 08 | `GET /articles/{slug}`, `GET/POST /articles/{id}/comments`, `DELETE /comments/{id}`, `POST /vote`, `POST /bookmark` |
| `UI-04` | `/login` | Khách | US-11 | `POST /auth/login`, `GET /users/me` |
| `UI-05` | `/register` | Khách | US-11 | `POST /auth/register` |
| `UI-06` | `/users/[username]` | Khách, User | US-01 | Cần xác nhận API hồ sơ công khai (xem Mục 9, `Q4`) |
| `UI-07` | `/me` | User | US-11 | `GET /users/me`, `PATCH /users/me` |
| `UI-08` | `/me/bookmarks` | User | US-03 | `GET /me/bookmarks`, `POST /articles/{id}/bookmark` |
| `UI-09` | `/dashboard/articles` | User (tác giả) | US-07 | `GET /me/articles`, `PUT /articles/{id}`, `DELETE /articles/{id}?confirm=true` |
| `UI-10` | `/editor/new`, `/editor/[id]` | Owner | US-06, 07 | `POST /articles`, `PUT /articles/{id}`, `POST /uploads/images`, `GET /tags` |
| `UI-11` | `/dashboard/series` | Owner | US-08 | `GET /series?scope=mine`, `DELETE /series/{id}?confirm=true` |
| `UI-12` | `/dashboard/series/new`, `/dashboard/series/[id]` | Owner | US-08 | `POST /series`, `PUT /series/{id}`, `GET /me/articles?status=PUBLISHED` |
| `UI-13` | `/series/[slug]` | Khách, User, Owner | US-08 | `GET /series/{slug}` |
| `UI-14` | `/admin/articles` | Admin | US-09 | `GET /admin/articles`, `PATCH /admin/articles/{id}/moderation` |
| `UI-15` | `/admin/tags` | Admin | US-10 | `GET /tags`, `POST /admin/tags`, `PUT /admin/tags/{id}`, `DELETE /admin/tags/{id}` |
| `UI-16` | Trạng thái hệ thống | Tất cả | Toàn hệ thống | Phản ánh mã `401/403/404/500` và trạng thái `Offline` |

Khách bấm Vote, Bookmark hoặc Bình luận được chuyển tới `/login?next=<url hiện tại>`. Sau đăng nhập chỉ chấp nhận `next` là đường dẫn nội bộ bắt đầu bằng `/` (chống open redirect); nếu không hợp lệ thì về `/`.

## 3. Luồng sử dụng

### 3.1. Khách tìm và đọc bài (`US-01`, `US-02`)

```mermaid
flowchart LR
    A["Trang chủ"] -->|"Nhập từ khóa"| B["Search: q + page=1"]
    B -->|"Chọn Tag"| C["Search: q + tag, page=1"]
    C -->|"Mở bài"| D["Chi tiết bài"]
    D -->|"Quay lại"| C
    C -->|"Không có kết quả"| E["Empty: xóa từ khóa hoặc Tag"]
    C -->|"API lỗi"| F["Error: nút Thử lại"]
```

- Từ khóa `q`, nhãn `tag` và `page` nằm trên URL; nút `Back` giữ nguyên bộ lọc. Đổi từ khóa hoặc Tag thì đưa `page` về `1`.
- `page_size` mặc định `10`, không cho phép vượt quá `50` (`NFR-02`). Chỉ hiển thị bài thỏa đồng thời `PUBLISHED`, `is_hidden = false`, `deleted_at IS NULL` (`BR-07`).

### 3.2. Thành viên xác thực và tương tác (`US-03`, `US-04`, `US-05`, `US-11`)

```mermaid
sequenceDiagram
    autonumber
    actor K as Khách / Thành viên
    participant UI as Trang bài viết
    participant L as /login
    participant API as REST API
    K->>UI: Bấm Bookmark / Vote / Bình luận khi chưa đăng nhập
    UI->>L: Chuyển tới /login?next=/articles/slug
    L->>API: POST /auth/login
    API-->>L: 200 {access_token, user}
    L->>UI: Quay lại đúng bài viết
    UI->>API: POST /articles/{id}/bookmark {saved: true}
    API-->>UI: 200 {article_id, saved: true}
    UI->>API: POST /articles/{id}/vote {value: 1}
    API-->>UI: 200 {user_vote, vote_score}
    UI->>API: POST /articles/{id}/comments {content, parent_id}
    API-->>UI: 201 Created (hoặc 400/422, giữ nguyên văn bản đang gõ)
```

Quy ước giao diện bắt buộc theo [ADR-0001](../adr/0001-pa03-baseline-decisions.md) và D09:

| Thao tác | Payload gửi API | Quy tắc hiển thị trên giao diện |
|---|---|---|
| Upvote / Downvote mới | `value = 1` hoặc `value = -1` | Khóa nút khi đang gửi; tô sáng lựa chọn và lấy `vote_score` từ phản hồi server (`BR-05`, `BR-09`). |
| Bấm lại đúng nút vote đang chọn | `value = 0` | UI hiểu là lệnh hủy phiếu; server xử lý theo trạng thái đích idempotent (`D01-07`). |
| Lưu / Bỏ lưu bài viết | `saved = true` / `false` | Nút phản ánh trường `saved` trả về (`D01-08`). Tại `/me/bookmarks`, bài có `article: null` hiện `"Bài viết không còn khả dụng"` và chỉ cho `Bỏ lưu` (`saved = false`). |
| Bình luận gốc & Trả lời cấp 2 | `{content, parent_id}` | `content` sau `trim()` dài `1..2000` ký tự; cấp 2 thụt lề (`32 px` desktop / `16 px` mobile) và **ẩn nút `Trả lời`** (`BR-06`). |
| Xóa bình luận | `DELETE /comments/{id}` | Nút `Xóa` chỉ hiện cho **tác giả bình luận** hoặc **Admin** (tác giả bài viết không có quyền xóa bình luận người khác nếu không phải Admin). Sau xóa hiện `"Bình luận đã bị xóa"`, ẩn tác giả & nút trả lời, giữ nguyên các reply con (`D01-03`). |

### 3.3. Tác giả soạn thảo Markdown và quản lý vòng đời bài (`US-06`, `US-07`)

```mermaid
flowchart TD
    D["Dashboard /dashboard/articles"] -->|"Viết bài mới / Sửa"| E["ByteMD Editor /editor/new · /editor/id"]
    E -->|"Chèn ảnh"| U{"PNG/JPEG/WebP <= 5 MB?"}
    U -->|"Hợp lệ"| E
    U -->|"413 / 415 / 422"| UE["Cảnh báo lỗi ngay tại thanh công cụ"]
    UE --> E
    E -->|"Lưu nháp"| S["POST/PUT status=DRAFT (cho phép nội dung đang dở)"]
    S --> D
    E -->|"Xuất bản"| V{"Đủ tiêu đề + nội dung sau trim,<br/>tối đa 5 Tag?"}
    V -->|"Không"| VE["Báo lỗi inline, cuộn & focus trường lỗi đầu tiên"]
    VE --> E
    V -->|"Có"| P["POST/PUT status=PUBLISHED"]
    P --> A["Chi tiết bài /articles/[slug]"]
    E -->|"Rời trang khi chưa lưu"| X["Dialog cảnh báo thay đổi chưa lưu"]
    E -->|"401 hoặc mất mạng khi lưu"| R["Giữ nguyên bản thảo phía client, yêu cầu đăng nhập/thử lại"]
```

- Bộ chọn nhãn chỉ lấy từ danh mục Tag hệ thống và khóa chọn thêm khi đạt `5/5` Tag (`BR-04`).
- Trên Dashboard (`UI-09`), thao tác `Đưa về nháp` mở hộp thoại giải thích bài sẽ tạm ẩn khỏi tìm kiếm và Series công khai; thao tác `Xóa` mở hộp thoại nguy hiểm (`confirm=true`, thực hiện soft delete qua `deleted_at` theo `D01-02`).

### 3.4. Quản lý Series và điều hướng chuỗi học tập (`US-08`)

```mermaid
flowchart LR
    L["UI-11 Series của tôi"] --> C["UI-12 Tạo / Sửa Series"]
    C --> M["Chọn bài PUBLISHED thuộc chính tác giả"]
    M --> O["Sắp xếp vị trí: kéo thả hoặc nút Lên/Xuống"]
    O --> S["Lưu nguyên tử: PUT /series/{id}"]
    S --> D["UI-13 Series công khai /series/[slug]"]
    D --> N["Điều hướng Bài trước / Bài sau trên UI-03"]
```

- Khi một bài từng thuộc Series chuyển về `DRAFT` hoặc bị `HIDDEN`, màn hình quản lý `UI-12` của chủ sở hữu vẫn giữ dòng bài đó kèm nhãn `Đang ở Bản nháp — tạm ẩn công khai` để bảo toàn `position` (`D01-06`), trong khi `UI-13` và thanh điều hướng công khai chỉ hiển thị các bài thỏa `BR-07`.

### 3.5. Admin kiểm duyệt bài viết và quản lý Tag (`US-09`, `US-10`)

```mermaid
flowchart TD
    A["UI-14 Admin Articles: chỉ PUBLISHED / HIDDEN"] --> H["Dialog Ẩn bài: bắt buộc nhập lý do"]
    A --> UH["Dialog Bỏ ẩn bài"]
    A --> X["Dialog Xóa vi phạm: cảnh báo đỏ tách biệt, confirm=true"]
    H --> R["Cập nhật dòng + toast"]
    UH --> R
    X --> R
    A -->|"409 ARTICLE_STATE_CHANGED"| T["Thông báo xung đột & nút Tải lại trạng thái hiện tại"]
    A --> TG["UI-15 Admin Tags /admin/tags"]
    TG --> TC["Modal Tạo / Sửa Tag + xem trước màu chip"]
    TC -->|"409 trùng normalized_name"| TD["Báo lỗi inline dưới ô Tên Tag (BR-10)"]
    TG --> TX["Dialog Xóa Tag: cảnh báo số bài bị gỡ liên kết article_tags"]
```

- Admin Panel dùng sidebar riêng có huy hiệu `ADMIN`, không có nút sửa nội dung bài của tác giả và **tuyệt đối không liệt kê hay đọc `DRAFT` của người khác** (`D01-01`).

## 4. Ma trận trạng thái bắt buộc cho từng màn hình

| Màn hình | `Loading` (Đang tải / Gửi) | `Empty` (Rỗng dữ liệu) | `Error` / Quyền truy cập | Trạng thái nghiệp vụ khác |
|---|---|---|---|---|
| `UI-01` Trang chủ, `UI-02` Search | `3–5` khung `ArticleCard Skeleton`, chip skeleton | `"Không tìm thấy bài viết phù hợp với từ khóa và Tag hiện tại."` + nút `Xóa bộ lọc` | Lỗi mạng/`500` kèm `request_id` + nút `Thử lại`; `422` tham số sai | Đang lọc (`Filtered`); trang vượt phạm vi trả danh sách rỗng + nút `Về trang 1` |
| `UI-03` Chi tiết bài | Skeleton tiêu đề, nội dung & `3` bình luận; nút Vote/Lưu khóa tạm khi gửi | Khối bình luận: `"Chưa có bình luận nào. Hãy mở đầu cuộc thảo luận!"` | `404` đồng nhất cho URL sai, `Draft` người khác, `Hidden` và bài đã xóa mềm (không lộ tiêu đề); lỗi comment `400/422` giữ nguyên văn bản | `Guest`, `Authenticated`, `Owner` (có menu Sửa/Về nháp), `In Series` |
| `UI-04` Login, `UI-05` Register | Nút giữ nguyên chiều rộng, hiện spinner & chống gửi lặp | — | `401` sai thông tin đăng nhập báo chung một thông báo; `409` trùng email hoặc `422` báo ngay dưới trường liên quan, giữ trường hợp lệ | Đăng ký thành công; không có trường chọn `role` (`BR-01`) |
| `UI-06` Hồ sơ công khai, `UI-07` `/me` | Skeleton thông tin & danh sách bài | `UI-06`: tác giả chưa có bài `PUBLISHED` | `UI-07` lưu lỗi giữ nguyên dữ liệu đã sửa; `UI-06` ẩn email/role/Draft | `View`, `Edit`, `Saving` |
| `UI-08` Bookmarks | `4` card ngang skeleton | `"Bạn chưa lưu bài viết nào"` + nút `Khám phá bài viết` | `401` tự chuyển `/login?next=/me/bookmarks` | Bài mất quyền công khai (`article: null`) hiện `"Bài viết không còn khả dụng"` + nút `Bỏ lưu` |
| `UI-09` Dashboard | Skeleton thống kê + `5` hàng bảng | `"Bạn chưa có bài viết nào"` + nút `+ Viết bài mới` | `401` chuyển login; `403` sang màn hình Không đủ quyền | Tab `Tất cả / Published / Draft`; dialog `Đưa về nháp` & `Xóa` |
| `UI-10` ByteMD Editor | Skeleton khi tải bài sửa; thanh trạng thái `Đang lưu...` / tiến trình upload ảnh | — | Lỗi thiếu tiêu đề/nội dung khi Publish, chọn `> 5` Tag, lỗi upload `413/415/422`, mất mạng hoặc `401` (luôn giữ nội dung phía client) | `New`, `Edit Draft`, `Saved`, `Unsaved Changes` dialog |
| `UI-11/12` Series của tôi & Editor | Skeleton danh sách / form | `UI-11`: hướng dẫn tạo Series đầu tiên; `UI-12`: nhắc xuất bản bài trước khi thêm | `403` không phải owner; `422` thêm bài `Draft`/trùng | `Create`, `Reorder` (kéo-thả & nút `↑/↓`), giữ dòng bài tạm về `Draft` |
| `UI-13` Series Detail | Skeleton đầu trang + danh sách | `404` với khách nếu Series chưa có bài công khai | — | Nút `Bài trước` ở bài đầu và `Bài sau` ở bài cuối chuyển `disabled` |
| `UI-14` Admin Articles | `6` hàng bảng skeleton; spinner nút xác nhận | `"Không có bài viết nào khớp bộ lọc kiểm duyệt"` | `403` với tài khoản `USER`; `409 ARTICLE_STATE_CHANGED` nhắc tải lại | `Confirm Hide` (có lý do), `Confirm Unhide`, `Confirm Delete` |
| `UI-15` Admin Tags | Skeleton bảng Tag | `"Chưa có nhãn phân loại nào"` + nút `+ Tạo Tag` | `409` trùng tên chuẩn hóa sau `trim().lower()` báo inline dưới ô Tên | `Create`, `Edit` (preview màu trực tiếp), `Confirm Delete` (cảnh báo số bài bị gỡ liên kết) |
| `UI-16` Hệ thống | — | — | `401`, `403`, `404`, `500` (hiển thị `request_id` nếu có), `Offline` | — |

## 5. Bố cục đáp ứng (Responsive `1440 / 768 / 375 px`)

| Khu vực / Thành phần | Desktop (`1440 px` · 12 cột · Container `1280 px`, Margin `80 px`) | Tablet (`768 px` · 8 cột · Container `704 px`, Margin `32 px`) | Mobile (`375 px` · 4 cột · Container `343 px`, Margin `16 px`) |
|---|---|---|---|
| **Header điều hướng** | Cao `64 px` sticky: Logo, menu ngang, ô tìm kiếm giữa (`420–520 px`), `Viết bài` + Avatar menu (hoặc `Đăng nhập / Đăng ký`) | Cao `60 px`: Logo, ô tìm kiếm gọn, nút `Viết bài` và nút mở Drawer menu | Cao `56 px`: Logo trái, icon tìm kiếm (mở thanh tìm toàn chiều ngang) và nút mở Drawer phải |
| **Trang chủ & Tìm kiếm** | Hero 2 cột, nội dung chính lưới `8/4` (thẻ bài ngang/lưới + cột phải Series nổi bật) | Hero 1 cột, lưới thẻ dọc 2 cột, khối Series xếp bên dưới danh sách bài | Xếp 1 cột dọc; dải chip Tag trượt ngang trong khung chứa; không tràn ngang toàn trang |
| **Chi tiết bài viết (`UI-03`)** | Cột nội dung `≤ 760 px` (`18 px/30 px`) + cột phải sticky (Vote, Bookmark, Mục lục, Series) | Cột nội dung rộng toàn khung; Mục lục thu gọn thành hộp đóng/mở đầu bài; thanh tương tác nằm dưới metadata | Padding gọn `16 px`; cụm `Upvote / Downvote / Lưu` cao tối thiểu `44 px`; Mục lục dạng accordion |
| **ByteMD Editor (`UI-10`)** | Khung soạn thảo chia đôi `50% / 50%` (trái viết Markdown, phải xem trước trực tiếp) | Thanh chuyển tab **`Viết | Xem trước`**, metadata xếp 2 cột | Hiển thị 1 tab tại một thời điểm; metadata xếp 1 cột; thanh `Lưu nháp / Xuất bản` ghim đáy (`sticky bottom`) không che vùng gõ |
| **Dashboard & Admin** | Sidebar cố định trái (`240 px`) + bảng dữ liệu nhiều cột (`DataTable`) | Sidebar thu thành `Drawer`; thẻ thống kê xếp lưới `2×2` | Sidebar là `Drawer`; **bảng chuyển thành danh sách thẻ dọc (`MobileCardRow`)**, thao tác phụ gom trong menu `⋯` |
| **Dialog / Modal** | Căn giữa rộng `480–640 px`, bo góc `16 px` | Căn giữa rộng `480–600 px` | Chuyển thành `Bottom Sheet` hoặc hộp thoại cách mép màn hình `16 px` |
| **Khối mã nguồn (`Code Block`)** | Cuộn ngang độc lập (`overflow-x: auto`) | Cuộn ngang độc lập | Cuộn ngang độc lập, không đẩy vỡ chiều ngang trang (`NFR-08`) |

## 6. Thành phần dùng lại và hệ Token

- **Component dùng chung:** `Button` (`Primary`, `Secondary`, `Ghost`, `Danger`, `Link`), `Input` / `PasswordInput` / `Textarea` / `SearchInput` / `TagMultiSelect` / `FileUpload`, `ArticleCard` (`Vertical`, `Horizontal`), `ArticleStatusBadge` (`Bản nháp`, `Đã xuất bản`, `Đã ẩn` — luôn có chữ kèm biểu tượng, không chỉ dùng màu), `VoteControl`, `BookmarkButton`, `SeriesNavigation`, `CommentThread` / `CommentComposer` (bộ đếm tối đa `2.000` ký tự), `Dialog` (xóa, ẩn, đưa về Draft, thay đổi chưa lưu), `Toast`, `InlineAlert`, `EmptyState`, `Skeleton`, `Pagination`, `DataTable` / `MobileCardRow`.
- **Design tokens:** Nền `#FFFFFF` / `#F7FBFE`, hành động chính `brand.blue.600 #0B8ACB` (hover `#0878B5`), chữ chính `#0F2948` / `#102033`, chữ phụ `#64748B`, viền `#CBD5E1`, trạng thái thành công `#16835B`, cảnh báo `#C66715`, nguy hiểm `#B73737`; font `Inter` (giao diện & bài đọc) và `JetBrains Mono` (mã nguồn). Ánh xạ sang Tailwind semantic classes (`bg-primary`, `text-secondary`, `border-default`, …) khi cài đặt ở `T06`/`T08`.

## 7. Khả năng tiếp cận (`NFR-09`) và an toàn nội dung (`NFR-05`)

- Độ tương phản chữ thường đạt `≥ 4.5:1`; vòng tiêu điểm (`0 0 0 3px rgba(11, 138, 203, 0.28)`) nhìn thấy rõ trên mọi điều khiển; thứ tự `Tab` đi theo bố cục thị giác; vùng chạm trên mobile tối thiểu `44 × 44 px`.
- Hộp thoại giữ focus bên trong (`focus trap`), đóng được bằng phím `Esc` và trả focus về nút kích hoạt khi đóng. Mọi nút chỉ có biểu tượng đều gắn `aria-label`.
- Thao tác sắp xếp thứ tự bài trong Series (`UI-12`) có nút bàn phím `Di chuyển lên / xuống` tương đương với kéo-thả chuột.
- Thông báo lỗi form gắn với trường qua `aria-invalid="true"` và `aria-describedby`, không chỉ báo bằng màu sắc. Tôn trọng tùy chọn `prefers-reduced-motion`.
- Markdown ở trang chi tiết và khung preview ByteMD đều qua bộ lọc sanitize allowlist (loại bỏ `<script>`, `<iframe>`, sự kiện `on*`, URL `javascript:` / `data:text/html`); bình luận và metadata người dùng chỉ render dạng văn bản thuần, không dùng `dangerouslySetInnerHTML` với dữ liệu chưa qua kiểm duyệt. Upload ảnh kiểm tra định dạng PNG/JPEG/WebP và dung lượng `≤ 5 MB` ngay ở client trước khi gửi (Backend vẫn kiểm tra lại MIME/magic bytes).

## 8. Truy vết yêu cầu

| User Story | Màn hình đáp ứng | Quy tắc nghiệp vụ & NFR chính |
|---|---|---|
| `US-01` | `UI-01`, `UI-03`, `UI-06`, `UI-16` | `BR-03`, `BR-07` · `NFR-01`, `NFR-05`, `NFR-08`, `NFR-11` |
| `US-02` | `UI-01`, `UI-02` | `BR-07` · `NFR-01`, `NFR-02`, `NFR-08` |
| `US-03` | `UI-03`, `UI-08` | `BR-05`, `D01-08` · `NFR-02`, `NFR-04`, `NFR-06` |
| `US-04` | `UI-03` | `BR-05`, `BR-09`, `D01-07` · `NFR-04`, `NFR-06`, `NFR-11` |
| `US-05` | `UI-03` | `BR-06`, `D01-03` · `NFR-04`, `NFR-05`, `NFR-06`, `NFR-09` |
| `US-06` | `UI-10` | `BR-04`, `D01-13` · `NFR-05`, `NFR-08`, `NFR-09` |
| `US-07` | `UI-09`, `UI-10` | `BR-02`, `BR-03`, `BR-04`, `BR-07`, `D01-02` · `NFR-04`, `NFR-05`, `NFR-09` |
| `US-08` | `UI-03`, `UI-11`, `UI-12`, `UI-13` | `BR-08`, `D01-06` · `NFR-04`, `NFR-06`, `NFR-09` |
| `US-09` | `UI-14`, `UI-16` | `BR-01`, `BR-07`, `D01-01` · `NFR-04`, `NFR-11`, `NFR-12` |
| `US-10` | `UI-15` | `BR-01`, `BR-10`, `D01-05` · `NFR-04`, `NFR-06`, `NFR-09` |
| `US-11` | `UI-04`, `UI-05`, `UI-07`, `UI-16` | `BR-01`, `D01-04`, `D01-11`, `D01-14` · `NFR-03`, `NFR-04`, `NFR-09` |

## 9. Điểm lệch và câu hỏi cần chốt khi tổng hợp D12 / D14

| ID | Vấn đề đối chiếu liên tài liệu | Đề xuất thống nhất của D08 | Người xác nhận |
|---|---|---|---|
| `Q1` | Prototype `devconnect-prototype.html` dùng palette xanh lá và còn nút `Theo dõi` / menu `Người dùng`, trong khi `Frontend Specs` và `Analysis Report` dùng xanh dương | Lấy `Frontend Specs` (White-First xanh dương) và [D08-ui-prototype.html](D08-ui-prototype.html) làm chuẩn; bỏ hẳn `Theo dõi` và `Admin Người dùng` | Nguyên |
| `Q2` | `Frontend Specs` ghi `"Bình luận này đã được xóa"`, còn `ADR-0001 D01-03` và D09 ghi `"Bình luận đã bị xóa"` | Dùng thống nhất chuỗi `"Bình luận đã bị xóa"` theo `ADR-0001` và D09 | Nguyên |
| `Q3` | `Frontend Specs` `UI-15` có cột "Số bài" cho Tag, nhưng D10 `P04` giới hạn `usage_count` trong phạm vi bài `PUBLISHED` còn sống của Admin để không lộ số lượng `Draft` | Cột "Số bài" ở Admin Tags chỉ hiển thị số bài công khai theo contract D10; trên chip Tag công khai không hiển thị số đếm | Trường, Quân |
| `Q4` | Trong bảng inventory `SYSTEM_DESIGN §4` chưa liệt kê riêng endpoint cho hồ sơ công khai `/users/[username]` (`UI-06`) | Đề xuất Quân/Trường chốt thêm `GET /users/{username}` + filter `author` cho `GET /articles`, hoặc giản lược `UI-06` khỏi phạm vi v1.0 trước `T06` | Quân, Trường |
| `Q5` | Upload ảnh (`U01`) trong D10 đang gắn cờ chờ chốt `P07` (cơ chế kiểm quyền đọc ảnh của bài `Draft`) | Editor thiết kế sẵn nút upload, thanh tiến trình và xử lý lỗi `413/415/422`; cách tải URL ảnh trong `Draft` tuân theo cơ chế `P07` khi Quân/Trường chốt | Quân, Trường |
| `Q6` | Xem trước bài `Draft`: `Frontend Specs` nêu xem từ editor/dashboard, còn D10 `A02` cho phép owner gọi `GET /articles/{slug}` với JWT | Hỗ trợ cả hai: live preview ngay trong Editor `UI-10`, và nút `Xem trước` ở Dashboard `UI-09` mở `/articles/[slug]` bằng token chủ sở hữu | Trường |
| `Q7` | Xóa bài ở Admin (`UI-14`) là soft delete (`deleted_at`), cần tránh nhầm với `Ẩn bài` (`is_hidden = true`, có thể `unhide`) | Tách riêng hai dialog: `Ẩn bài` (màu cảnh báo, có thể mở lại) và `Xóa vi phạm` (màu đỏ nguy hiểm, ẩn vĩnh viễn khỏi hệ thống và không có nút khôi phục trên UI) | Quân |

## 10. Checklist hoàn tất D08

- [x] Có sơ đồ Screen Map và bảng ánh xạ đủ 16 nhóm màn hình (`UI-01`…`UI-16`), route, quyền truy cập và API tương ứng.
- [x] Có bản mẫu tương tác [D08-ui-prototype.html](D08-ui-prototype.html) kế thừa PA02, bổ sung đầy đủ Auth/Hồ sơ, ByteMD Editor, Series, Admin và bộ chuyển đổi kích thước `1440 / 768 / 375 px` + trạng thái `Default / Loading / Empty / Error`.
- [x] Luồng sử dụng A–E bao phủ trọn vẹn `US-01`…`US-11` và khớp quy ước vote `0`, bookmark `saved`, `"Bài viết không còn khả dụng"`, bình luận 2 cấp theo `ADR-0001` & D09.
- [x] Quy định rõ khả năng tiếp cận bàn phím/focus (`NFR-09`) và sanitize chống XSS (`NFR-05`).
- [x] Lập bảng truy vết `US / BR / NFR` và ghi nhận minh bạch các điểm phụ thuộc `Q1–Q7` cho bước tổng hợp D12/D14.
- [ ] Trần Văn Nguyên peer-review, duyệt output và ghép tóm tắt vào Mục 5 `docs/DevConnect-DesignReport.md`; cập nhật link minh chứng PR vào workbook PA03.

## Changes

- 05/12/2026: tạo đặc tả D08 (`D08-ui-flow.md`) và bổ sung bản mẫu tương tác tự chứa (`D08-ui-prototype.html`) đối chiếu từ `Frontend Specs`, prototype PA02, `ADR-0001`, D09 và D10 draft.
