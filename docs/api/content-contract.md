# D10 — API Article, Search, Upload, Series, Tag và Admin

> Bản thiết kế tích hợp để nộp PA03 ngày 05/12/2026 nằm tại [Design Report](../../submissions/PA03/24120218_24120486_24120245_24120205.md), Mục 4–7. Bản đó chốt media_assets/controlled read, scope hồ sơ và các quyết định P01–P07; tài liệu D10 bên dưới giữ lịch sử đề xuất và bàn giao, không thay kết luận của bản nộp.

Owner: Trần Nhật Trường (24120486). Reviewer: Nguyễn Đức Quân; phối hợp Việt/Nguyên.
Ngày cập nhật: 05/12/2026. Baseline đối chiếu: develop `553eff1`, ADR-0001 và D03 bản `c7e934b`, D04/D05 đã merge qua PR #2/#3; bổ sung đối chiếu [D08 tại dc66176](https://github.com/Ducquanbm2/DevConnect/blob/dc66176ea6b6cd38249ea938d91a722c073c6fd2/docs/design/D08-ui-flow.md) qua PR #6, chưa merge.
Trạng thái: **Draft / chưa duyệt**, chưa có endpoint nào dưới đây được triển khai trong snapshot. Đây là đề xuất cụ thể để đóng các khoảng trống contract, không xác nhận D03/D05/D14 đã được duyệt. Đọc SYSTEM_DESIGN §4 để biết inventory gốc; tài liệu này đặc tả 18 operation thuộc Trường, không thay Auth hoặc tương tác của người khác.

## 1. Quy ước chung

- Base `/api/v1`, JSON UTF-8; upload dùng multipart/form-data.
- Bearer JWT cho route bảo vệ. Guest được gọi public; nếu gửi token sai/hết hạn thì 401, không âm thầm đổi thành Guest. Token hợp lệ còn cần User tồn tại/active; Quân cung cấp dependency xác thực ở T03.
- Owner so sánh với current_user.id. Admin không có quyền đọc Draft người khác hoặc sửa nội dung thay tác giả.
- Success đơn: `{ "success": true, "message": "...", "data": ... }`.
- Success danh sách: `{ "success": true, "data": [], "meta": { "page": 1, "page_size": 10, "total_items": 0, "total_pages": 0 } }`.
- Error: `{ "success": false, "error": { "code": "...", "message": "...", "details": null } }`. Validation details đề xuất là mảng `{field,code,message}`, không echo token/nội dung private.
- `page`: integer ≥1, default 1; `page_size`: integer 1..50, default 10. Sai trả 422. Trang vượt phạm vi trả 200 data=[], metadata tổng thật. total_pages=ceil(total_items/page_size), 0 khi rỗng.
- Query chưa biết và JSON field ngoài schema: đề xuất 422 `VALIDATION_ERROR`; mọi schema từ chối trường server-only. ID integer dương, JSON không nhận bool làm integer. Dates output UTC RFC3339 với offset Z hoặc +00:00.
- Bài public khi `status='PUBLISHED' AND is_hidden=false AND deleted_at IS NULL`. Item/count/Series navigation đều cùng predicate; không lộ metadata hoặc count của Draft.
- Error order: route bảo vệ xác thực trước; role Admin trước lookup target; lookup + kiểm quyền trước ghi dữ liệu; schema validation có thể do framework xử lý sớm nhưng không được làm lộ nội dung private. Detail public không thấy tài nguyên luôn dùng lỗi chung 404.
- Chưa có endpoint restore, đổi owner hoặc hard delete Article. URL/slug không được dùng để đọc file path.
- Các POST tạo tài nguyên không có idempotency key ở phiên bản này: nếu mất phản hồi, client kiểm tra lại danh sách quản lý trước khi tạo lại; retry mù có thể tạo bản ghi/file thứ hai. PUT là thay thế đầy đủ, không cam kết giữ nguyên updated_at khi gửi lại. DELETE Article/Series trả 404 khi đã xóa; moderation revision và xác nhận xóa Tag có quy tắc retry riêng bên dưới.
- Đề xuất response có dữ liệu owner/private hoặc Admin dùng `Cache-Control: private, no-store`. Khi có optional token, không chia sẻ response đã phân quyền cho guest/user khác qua CDN, SSR hoặc application cache. JWT chỉ trong Authorization/session hợp lệ, không nằm trong URL preview, log hoặc link chia sẻ. Frontend phải bỏ dữ liệu private khi đổi tài khoản/đăng xuất.

Bàn giao cho D08/T06/T08: [content-frontend-handoff.md](content-frontend-handoff.md), gồm trả lời Q1–Q7, owner lookup bằng ID và ví dụ PUT đầy đủ. Đây là phần của D10; không thay reviewer D08 là Nguyên hoặc xác nhận P01–P07 đã được duyệt.

## 2. Schema request

Các giới hạn nhỏ hơn DB là **đề xuất cần duyệt**. Chuỗi dùng số ký tự Unicode; file dùng byte. Không chặn Draft rỗng chỉ vì muốn Published hợp lệ: UC-07 A2 cho phép Draft theo quy tắc tối thiểu.

### ArticleWrite — POST/PUT

| Field | Type | Required / default | Validation |
|---|---|---|---|
| title | string | Có | trim; 0..255; Published phải ≥1 |
| content_markdown | string | Có | 0..100.000 ký tự; Published sau trim phải ≥1; giữ nguyên nội dung khi lưu |
| summary | string hoặc null | Không / null | ≤500 |
| cover_image_url | string hoặc null | Không / null | ≤500; HTTP(S) hoặc URL local do server cấp theo policy §7; cấm javascript/data/file URL. URL local phải kiểm ownership/quyền sử dụng, không chỉ kiểm prefix |
| status | enum DRAFT,PUBLISHED | POST không / DRAFT; PUT có | Không nhận HIDDEN |
| tag_ids | array[positive int] | Không / [] | 0..5 ID, không trùng; tất cả tồn tại |

PUT thay thế đầy đủ nhóm trường này: title/content/status bắt buộc; summary/cover/tag_ids bỏ qua sẽ về default. Không có cập nhật một phần ngầm. `id,author_id,slug,is_hidden,view_count,published_at,deleted_at,created_at,updated_at` không nhận từ client.

### SeriesWrite — POST/PUT

| Field | Type | Required / default | Validation |
|---|---|---|---|
| title | string | Có | trim, 1..255 |
| description | string hoặc null | Không / null | ≤10.000 |
| article_ids | array[positive int] | Không / [] | Đề xuất ≤200, không trùng, thứ tự array là position 1..n |

PUT thay thế đầy đủ danh sách membership. Owner đọc detail với token sẽ nhận toàn bộ article_ids đã lưu để không làm mất bài đang Draft khi reorder. Bài thêm mới phải cùng owner và public; bài đã có rồi về Draft/hidden vẫn được giữ/reorder theo ADR, soft-deleted chỉ được giữ hoặc bỏ, không thêm mới. Mọi kiểm tra xong trước commit; không công khai metadata bài không public. Slug do server tạo, ổn định.

### TagWrite — POST/PUT admin

| Field | Type | Required / default | Validation |
|---|---|---|---|
| name | string | Có | trim, 1..64; normalized_name=trim(name).lower(), cũng ≤64 |
| description | string hoặc null | Không / null | ≤255 |
| color_hex | string | Không / #3B82F6 | Regex `^#[0-9A-Fa-f]{6}$`, chuẩn output chữ hoa |

PUT thay đầy đủ. Server sinh slug ≤80, giữ slug khi rename; normalized_name/slug không nhận từ client. Unique không phân biệt hoa thường dựa normalized_name. Slug collision giữa các tên khác nhau được suffix, không thay đổi normalized_name để né unique.

### ModerationWrite

`action`: required enum hide/unhide/delete; `reason`: required string trim 1..500; `confirm_delete`: boolean default false, phải true cho delete. Đề xuất optimistic check qua `expected_updated_at` required RFC3339 timestamp, sai revision trả 409 `ARTICLE_STATE_CHANGED`. Mọi trường khác bị từ chối. Request lặp cần đọc lại timestamp; không thực hiện mù trên phiên bản cũ, khớp UC-09 A3.

## 3. Schema response

| Schema | Fields, type và giới hạn |
|---|---|
| AuthorSummary | id positive int; username string ≤64; full_name string ≤120 hoặc null; avatar_url string ≤500 hoặc null. Không email/password/role |
| Tag | id positive int; name string 1..64; normalized_name string 1..64; slug string ≤80; description string ≤255/null; color_hex #RRGGBB; created_at timestamp |
| ArticleSummary | id int; title string ≤255; slug ≤280; summary ≤500/null; cover_image_url ≤500/null; author AuthorSummary; tags array[Tag] ≤5; status enum; is_hidden bool; view_count int≥0; vote_score int; published_at timestamp/null; created_at,updated_at timestamp |
| ArticleDetail | ArticleSummary + viewer_state null cho Guest hoặc {user_vote:-1/0/1,saved:boolean} cho authenticated current_user; content_markdown string ≤100.000; content_html string (render an toàn, không cam kết giới hạn bằng Markdown); deleted_at timestamp/null chỉ ở quản lý nếu policy cho phép |
| ArticleWriteResult | ArticleDetail của bài chính owner, không trả secret; xóa trả data={id,deleted_at} |
| SeriesSummary | id int; title ≤255; slug ≤280; description ≤10.000/null; author AuthorSummary; article_count int≥0 theo scope được phép; created_at/updated_at timestamp |
| SeriesPublicDetail | SeriesSummary + articles array[ArticleSummary] public theo position; navigation array[{article_id:int,position:int,previous_slug:string/null,next_slug:string/null}]; bỏ qua thành viên không public |
| SeriesOwnerMember | article_id positive int; position positive int; state enum PUBLISHED,DRAFT,HIDDEN,DELETED; article ArticleSummary hoặc null. Ưu tiên state DELETED rồi DRAFT rồi HIDDEN rồi PUBLISHED; article=null cho soft-deleted, không trả title/slug/content của bản đã xóa |
| SeriesOwnerDetail | SeriesPublicDetail + article_ids array[int] và memberships array[SeriesOwnerMember] đầy đủ theo position, chỉ owner có token; article_count ở owner tính membership, không dùng làm public count. articles/navigation vẫn chỉ public; memberships có Draft/hidden của chính owner để dựng UI quản lý |
| UploadResult | url string ≤500; mime_type enum image/png,image/jpeg,image/webp; size_bytes int 1..5.242.880; width,height positive int |
| ModerationResult | id int; status enum; is_hidden bool; deleted_at timestamp/null; updated_at timestamp |

vote_score ở response Article lấy tổng Vote theo BR-09, phối hợp module Nguyên; chưa có dữ liệu thì 0. Comment dùng endpoint Nguyên, không nhúng danh sách không phân trang vào detail. Thuộc tính computed/read-only không cần thêm cột ORM. Public có thể trả status/is_hidden của bài public vì luôn PUBLISHED/false; không bao giờ dùng schema này để lộ Draft người khác.

## 4. Các endpoint và lỗi cụ thể

Mọi endpoint áp dụng 422 validation và 500 INTERNAL_ERROR chung, không lộ SQL/path/stacktrace. Route bảo vệ có 401 UNAUTHORIZED; Admin route có 403 FORBIDDEN. Các lỗi phụ dưới đây bổ sung lỗi chung.

### A01 — GET /articles

- Quyền Public. Query q string trim ≤255 default rỗng, tag string slug ≤80 hoặc bỏ trống, page/page_size theo §1.
- q substring literal, không phân biệt hoa thường trên title; `%`, `_`, `\\` được escape khi ILIKE; q rỗng nghĩa không lọc title. Tag không tồn tại cho kết quả rỗng. q và tag kết hợp AND.
- Chỉ bài public; sort published_at DESC,id DESC; ArticleSummary phân trang. Query/count không nhân bản Article nếu join Tag.
- 200; 422 query sai. Không có lỗi 404 vì không tìm thấy từ khóa/tag.

### A02 — GET /articles/{slug}

- Public với optional token. slug 1..280 ký tự, không có dấu /.
- 200 ArticleDetail nếu public; owner đọc được bài Draft/hidden chưa xóa của mình. Admin đọc được bài status=PUBLISHED, kể cả hidden, để mở nội dung từ vùng kiểm duyệt; dùng cùng route với Bearer JWT, không thêm operation ngoài inventory. Bài soft-deleted luôn 404.
- Guest/User B đọc Draft A hoặc bài hidden không thuộc mình: 404 ARTICLE_NOT_FOUND. Admin đọc Draft A cũng luôn 404. Cùng message và details=null; không tiết lộ title/author/slug. Quyền Admin không thay ownership của A04/A05.
- Đề xuất không tăng view_count ở lần đọc trong bản đầu tiên vì UC-01 cho phép tùy chọn thống kê; vẫn trả giá trị lưu sẵn.

### A03 — POST /articles

- User. Body ArticleWrite. 201 ArticleWriteResult.
- author_id từ current_user, slug server sinh: ASCII lower hyphen từ title, fallback article, suffix ngẫu nhiên đủ độ dài khi trùng; giới hạn ≤280. Unicode title được giữ, không bỏ dấu title.
- Draft rỗng lưu được; Published bắt buộc title/content. published_at đặt lần đầu publish, giữ khi về Draft/tái xuất bản (đề xuất).
- 422 TAG_LIMIT_EXCEEDED/TAG_IDS_DUPLICATE/TAG_NOT_FOUND/PUBLISH_CONTENT_REQUIRED; 409 SLUG_CONFLICT khi không thể tạo unique sau số lần thử hữu hạn; không lưu dở Article/link.

### A04 — PUT /articles/{id}

- Owner; ArticleWrite với status bắt buộc. 200 ArticleWriteResult.
- 404 ARTICLE_NOT_FOUND nếu thiếu/soft-deleted; 403 FORBIDDEN nếu tồn tại nhưng không owner, kể cả Admin. Error không kèm metadata Article.
- Các lỗi tag/publish/validation giống A03. Giữ slug/author và is_hidden; updated_at đổi. Không cho payload gỡ hidden. Transaction gồm Article và tag links.

### A05 — DELETE /articles/{id}

- Owner; query confirm boolean required true. 200 data={id:int,deleted_at:timestamp}; đặt soft delete, không cascade.
- 422 CONFIRMATION_REQUIRED nếu không confirm; 404 nếu không tồn tại/đã xóa; 403 không owner. Không có restore.

### A06 — GET /me/articles

- User. Query page/page_size; status optional DRAFT/PUBLISHED. 200 ArticleSummary phân trang của current_user, gồm hidden nhưng loại soft-deleted; sort updated_at DESC,id DESC. Không nhận author_id query.
- 422 filter sai. Nguyên/Việt không dùng public feed để quản lý Draft.
- Đề xuất query `id` positive int optional để UI-10 tải lại editor theo Article ID mà không quét mọi trang. Kết hợp AND với status nếu có, luôn lọc current_user và deleted_at IS NULL; thiếu/khác owner/đã xóa trả 200 data=[] và total_items=0, không lộ tồn tại. Khớp tối đa một bài, total_items=1; frontend đặt page=1 rồi lấy slug gọi A02 để nhận content_markdown. Không thêm endpoint GET bằng ID ngoài inventory.

### U01 — POST /uploads/images

- User; multipart đúng một field file; response 201 UploadResult.
- Đề xuất M=5*1024*1024=5.242.880 byte; từ chối file rỗng 422 IMAGE_INVALID; M+1 trả 413 FILE_TOO_LARGE; MIME/format ngoài PNG/JPEG/WebP trả 415 IMAGE_TYPE_UNSUPPORTED; nội dung không decode được 422 IMAGE_INVALID. MIME khai báo phải khớp format nội dung, image/jpg không tự coi là image/jpeg.
- Kiểm extension gốc khớp một trong png/jpg/jpeg/webp, MIME và format decode thực; tên lưu có extension từ format đã xác minh, không dùng đường dẫn/tên client. Decode/verify thật, không chỉ kiểm magic bytes; stream phải dừng khi vượt M. Xóa file tạm khi request lỗi; nếu upload đã thành công nhưng chưa gắn bài, retention/cleanup theo §7, không gọi đó là lỗi request. Đề xuất cap 25 triệu pixel, 422 IMAGE_DIMENSIONS_EXCEEDED; cap cần duyệt.
- 500 UPLOAD_STORAGE_ERROR với message chung khi không ghi được; không echo filesystem path.
- **Blocked bởi quyết định ảnh (§7):** không coi /uploads là static public mặc định. ADR D01-13 yêu cầu kiểm quyền khi gắn ảnh; vẫn phải chốt quyền đọc ảnh Draft, metadata ownership, ảnh dùng chung và cleanup. U01 chưa đủ đầu vào T04 cho tới khi Quân/Việt review cơ chế cụ thể; URL ngẫu nhiên không thay authorization.

### S01 — GET /series

- Public; page/page_size; đề xuất query scope enum public/mine default public. scope=mine yêu cầu User, trả Series của current_user kể cả rỗng; scope public chỉ Series có ≥1 bài public, article_count chỉ số bài public.
- 200 SeriesSummary phân trang, sort created_at DESC,id DESC. scope mine thiếu token: 401; scope sai: 422. Không thêm route quản lý ngoài inventory gốc.
- Đề xuất query `id` positive int optional. UI-12 dùng `scope=mine&id=<id>&page=1` lấy slug rồi gọi S02 nhận SeriesOwnerDetail, kể cả Series rỗng. Với scope public vẫn áp dụng điều kiện có bài public; id không bỏ qua visibility. Không khớp trả 200 data=[] và total_items=0; khớp tối đa một Series. Không cần quét trang hoặc thêm route GET theo ID.

### S02 — GET /series/{slug}

- Public + optional token; slug 1..280. 200 SeriesPublicDetail, hoặc SeriesOwnerDetail nếu đúng owner.
- 404 SERIES_NOT_FOUND nếu không tồn tại, hoặc không có bài public và không phải owner. Public không nhận article_ids/private metadata. Điều hướng bỏ qua Draft/hidden/deleted, nhưng position output giữ giá trị lưu, có thể có khoảng trống.
- Owner response có memberships như §3, gồm Draft/hidden thuộc chính mình. Soft-deleted chỉ giữ article_id/position/state, article=null để UI cho bỏ khỏi Series mà không lấy lại nội dung đã xóa. Guest/B/Admin không sở hữu chỉ nhận SeriesPublicDetail, không nhận memberships hoặc article_ids.

### S03 — POST /series

- User; SeriesWrite. 201 SeriesOwnerDetail (Series rỗng được phép tạo).
- 422 SERIES_DUPLICATE_ARTICLE, SERIES_ARTICLE_INVALID (thiếu/Draft/hidden/deleted) hoặc VALIDATION_ERROR; 403 SERIES_ARTICLE_FORBIDDEN nếu bài khác owner nhưng không trả metadata. Kiểm private lookup không lộ nội dung.
- Một transaction tạo Series+links; rollback mọi lỗi; author/slug server cấp.

### S04 — PUT /series/{id}

- Owner; SeriesWrite thay đầy đủ. 200 SeriesOwnerDetail. 404 SERIES_NOT_FOUND; 403 FORBIDDEN không owner; các lỗi membership như S03 với ngoại lệ giữ membership cũ nêu §2.
- Đề xuất khóa row Series trong transaction khi reorder để serialize update, không tạo position trùng tạm thời. Last completed write wins khi không có expected revision; scope không hỗ trợ cộng tác đồng thời nhiều người.

### S05 — DELETE /series/{id}

- Owner; confirm=true required query. 200 data={id:int}; xóa Series/link vật lý, không xóa Article.
- 404 SERIES_NOT_FOUND; 403 FORBIDDEN; 422 CONFIRMATION_REQUIRED.

### G01 — GET /tags

- Public; page/page_size. 200 Tag phân trang, sort normalized_name ASC,id ASC. Không trả article usage count công khai để tránh count Draft. 422 query sai.

### M01 — GET /admin/articles

- Admin. Query page/page_size, visibility enum visible/hidden optional. 200 ArticleSummary phân trang, sort updated_at DESC,id DESC.
- Luôn lọc status=PUBLISHED, deleted_at IS NULL; hidden tùy filter. Không Draft, kể cả count/filter metadata. 422 filter sai, 401/403 như §1.
- Khi mở bài để kiểm duyệt, UI dùng A02 với token Admin; quyền đọc hidden Published được kiểm ở service, không biến hidden thành public.

### M02 — PATCH /admin/articles/{id}/moderation

- Admin; ModerationWrite. 200 ModerationResult. Action hide/unhide đổi is_hidden; delete đặt deleted_at, không hard delete.
- 404 ARTICLE_NOT_FOUND nếu thiếu/Draft/đã xóa; 409 ARTICLE_STATE_CHANGED nếu updated_at không còn khớp, kể cả request lặp; 422 CONFIRMATION_REQUIRED cho delete thiếu true; 422 VALIDATION_ERROR action/reason sai.
- Ghi actor/object/action/result/request_id, không log token/Markdown. Owner update không gỡ hidden. Không thêm endpoint sửa nội dung thay tác giả.
- Kiểm expected_updated_at và mutation phải nguyên tử trong cùng transaction (row lock hoặc conditional update), không check trước transaction rồi ghi sau. Khi 409, UI tải lại và xin xác nhận thao tác trên revision mới; không tự retry với timestamp mới.

### M03 — POST /admin/tags

- Admin; TagWrite. 201 Tag; 409 TAG_NAME_EXISTS (normalized_name trùng) hoặc SLUG_CONFLICT; 422 VALIDATION_ERROR.
- DB unique quyết định khi concurrent insert. Không echo SQL khi IntegrityError, rollback transaction.

### M04 — PUT /admin/tags/{id}

- Admin; TagWrite thay đầy đủ. 200 Tag; 404 TAG_NOT_FOUND; 409 TAG_NAME_EXISTS; 422 VALIDATION_ERROR.
- Tên normalized của chính tag không conflict; slug giữ ổn định; không có updated_at trong ORM Tag.

### M05 — DELETE /admin/tags/{id}

- Admin; query confirm bool default false, expected_usage int≥0 required khi confirm=true.
- Đề xuất bảo vệ Draft theo §7: usage_count chỉ đếm liên kết tới bài status=PUBLISHED, deleted_at IS NULL (gồm hidden thuộc phạm vi Admin); không đếm Draft hoặc bài đã xóa. UI ghi rõ “số bài trong phạm vi kiểm duyệt”, không gọi đây là tổng mọi liên kết.
- Không confirm: không xóa; 409 TAG_DELETE_CONFIRMATION_REQUIRED, details={tag_id:int,usage_count:int}; frontend hỏi xác nhận kể cả usage=0.
- Confirm=true: trong transaction khóa/kiểm usage_count cùng scope; khác expected_usage trả 409 TAG_USAGE_CHANGED với số mới trong scope đó. Nếu khớp: 200 data={id:int}, xóa Tag và toàn bộ link bằng cascade, giữ Article. Không trả tổng removed_links hoặc số liên kết private bị xóa. Policy số liệu này phải được Quân duyệt trước triển khai M05.
- Khóa phải phối hợp đường gắn tag ở T04 để không có link mới xen giữa check/delete; quyết định triển khai PostgreSQL cần review Quân. 404 TAG_NOT_FOUND; 422 query sai; 401/403 chung.
- usage_count chỉ trong Admin response, không lộ title/tác giả/ID/số lượng Draft. Khi 409 UI tải lại cảnh báo trước xác nhận; sau xóa lặp trả 404 TAG_NOT_FOUND.

## 5. Ví dụ HTTP

Token dưới đây là placeholder, không credential thật. Không đưa token thật vào evidence.

```http
POST /api/v1/articles HTTP/1.1
Authorization: Bearer <USER_A_TOKEN>
Content-Type: application/json

{"title":"","content_markdown":"","status":"DRAFT","tag_ids":[]}
```

Kỳ vọng 201, data.id server tạo, status DRAFT, author A. Đây là ví dụ schema dự kiến, chưa thực thi.

```http
PUT /api/v1/articles/42 HTTP/1.1
Authorization: Bearer <USER_A_TOKEN>
Content-Type: application/json

{"title":"Học FastAPI","content_markdown":"# Mở đầu\nNội dung bài","status":"PUBLISHED","tag_ids":[1,2]}
```

Kỳ vọng 200 nếu fixture 42 thuộc A và tags 1/2 tồn tại. Owner không được truyền is_hidden.

```http
GET /api/v1/articles?q=fastapi&tag=python&page=1&page_size=10 HTTP/1.1
```

Kỳ vọng 200 envelope phân trang; chỉ bài public khớp cả q/tag. Guest đọc slug Draft:

```json
{"success":false,"error":{"code":"ARTICLE_NOT_FOUND","message":"Không tìm thấy bài viết.","details":null}}
```

```http
POST /api/v1/series HTTP/1.1
Authorization: Bearer <USER_A_TOKEN>
Content-Type: application/json

{"title":"FastAPI cơ bản","description":null,"article_ids":[42,43]}
```

Kỳ vọng 201 nếu cả hai bài public thuộc A; position 1/2, article_ids chỉ owner nhận.

```http
PATCH /api/v1/admin/articles/42/moderation HTTP/1.1
Authorization: Bearer <ADMIN_TOKEN>
Content-Type: application/json

{"action":"hide","reason":"Nội dung cần kiểm tra","expected_updated_at":"2026-12-03T03:00:00Z"}
```

200 khi revision khớp; 409 nếu bài đã thay đổi. Đề xuất hợp đồng revision phải được duyệt.

```http
DELETE /api/v1/admin/tags/2?confirm=true&expected_usage=3 HTTP/1.1
Authorization: Bearer <ADMIN_TOKEN>
```

200 nếu usage trong phạm vi Admin vẫn là 3; data chỉ có id. Tag và mọi liên kết của nó bị xóa, Article còn nguyên; không công bố số liên kết Draft. Upload multipart field file có ảnh PNG thật trả 201; header Content-Type=text/plain chứa văn bản đổi đuôi .png trả 415 theo U01.

## 6. Acceptance Criteria và quyết định cần duyệt

| AC | Kỳ vọng có thể kiểm chứng | US / BR / NFR |
|---|---|---|
| AC-C01 | Guest/User B không thấy Draft/hidden/deleted qua list/detail/count/search; A đọc Draft của mình được; Admin chỉ đọc Published/hidden còn sống, không Draft người khác | US-01/02/07/09, BR-03/07, NFR-04 |
| AC-C02 | q+tag AND, literal wildcard, total/trang cuối/rỗng đúng | US-02, NFR-01/02 |
| AC-C03 | owner CRUD/lifecycle; không mass-assign; Published nội dung rỗng bị chặn, Draft tối thiểu lưu được | US-06/07, BR-02/03 |
| AC-C04 | tối đa 5 tag, tag sai/trùng/6 tag không ghi dở transaction | US-07, BR-04, NFR-06 |
| AC-C05 | ảnh thật ≤M nhận, MIME giả/hỏng/M+1 chặn, tên safe và cleanup | US-06, NFR-05 |
| AC-C06 | Series cùng author, reorder atomic, giữ membership Draft, public navigation không lộ Draft | US-08, BR-08, NFR-06 |
| AC-C07 | admin-only moderation, không đọc Draft, hide/delete mất khỏi mọi đường public, có log | US-09, BR-07, NFR-04/11 |
| AC-C08 | Tag trim/lower unique kể cả race, xác nhận usage đúng scope, Article còn, không lộ số liên kết Draft | US-10, BR-03/10, NFR-04/06 |
| AC-C09 | Markdown render HTML sanitize ở read/preview, code block và GFM vẫn dùng được | US-01/06, NFR-05 |

Những lựa chọn ở §7 cần Quân/Việt/Nguyên review theo phạm vi. Đề xuất giữ Markdown gốc trong DB, render HTML rồi sanitize output; preview của Việt dùng cùng allowlist, không sanitize Markdown thô thay output HTML. Cấm script/event handler/unsafe URL và không để tính năng Markdown tải file tùy ý trên server. Server không fetch ảnh HTTP(S) do client gửi để validate nội dung Article; ảnh remote có thể làm lộ request của người đọc tới host ảnh và UI phải xử lý theo policy đã duyệt. Chưa có package renderer/image decoder trong requirements; dependency bổ sung cần review ở T04. content_html là computed output, không thêm column DB.

## 7. Bảng quyết định bàn giao

Đây là phương án cụ thể để reviewer quyết định, chưa phải approval. Các operation giữ nguyên tổng 18; mở rộng phục vụ media hoặc schema storage phải được review riêng nếu cần.

| ID | Phương án đề xuất / điều kiện kiểm chứng | Reviewer / trạng thái |
|---|---|---|
| P01 — Input/lifecycle | Draft title/content rỗng được lưu; Published cần cả hai. PUT đầy đủ, slug ổn định, published_at giữ lần xuất bản đầu; server-only field bị từ chối | Quân/Việt; chờ duyệt |
| P02 — Limits | M=5.242.880 byte, 25 triệu pixel; Markdown 100.000, Series description 10.000, max 200 membership; client/server cùng giới hạn | Quân/Việt; chờ duyệt |
| P03 — Series | Giữ/reorder membership đã Draft/hidden; soft-deleted có thể giữ/bỏ; chỉ thêm mới bài public cùng owner. Owner nhận article_ids đầy đủ, public không nhận/count private | Quân/Việt; chờ duyệt |
| P04 — Xóa Tag | usage_count chỉ trong phạm vi Published còn sống của Admin; xóa mọi link nhưng không trả tổng link private. Khóa đường gắn Tag và đường xóa trong cùng protocol | Quân; chờ duyệt, cần chốt số liệu cảnh báo không rò Draft |
| P05 — Moderation | A02 cho Admin đọc hidden Published; Draft người khác vẫn 404. M02 dùng expected_updated_at với check+write nguyên tử; audit không log nội dung private | Quân/Việt; đối chiếu ADR D01-01 và UC-09 |
| P06 — Render | Lưu Markdown gốc, render rồi sanitize HTML/preview cùng allowlist; ngăn script/unsafe URL, giữ code block/GFM | Quân/Việt; chờ duyệt renderer/allowlist |
| P07 — Ảnh local | Đề xuất ảnh chưa công khai chỉ owner đọc/gắn; khi có tham chiếu từ Article public thì phục vụ public; khi bài không còn public, truy cập mới phải kiểm quyền lại. Cần chốt policy ảnh nhiều bài/cache/retention và cơ chế xác thực read; không cam kết thu hồi bản sao đã tải | Quân/Việt/Trường; **chưa đủ đầu vào U01** |

Phần đối chiếu D08 ngày 05/12 bổ sung query id ở A06/S01 và memberships chỉ owner ở S02 để dựng UI-10/UI-12 sau reload. Các bổ sung này vẫn cần Quân/Việt review cùng P01/P03; public profile/author filter của D08 Q4 chưa có trong 18 operation và chưa được tự thêm. Phạm vi xác nhận của Trường và các việc chờ Quân/Nguyên nằm trong bản bàn giao liên kết ở §1.

Để đóng P07 phải có bằng chứng thiết kế cho: (1) metadata ownership ảnh và khả năng gắn vào Draft trước khi có Article ID; (2) kiểm ảnh local trong cover và URL Markdown, không chỉ cover; (3) GET ảnh không bypass quyền qua static mount/Nginx; (4) Guest/B/Admin không đọc ảnh chỉ thuộc Draft A; (5) ảnh tham chiếu nhiều bài, publish/unpublish/hide/delete và cache cùng policy; (6) cleanup upload chưa gắn và backup/restore. Cơ chế metadata lưu ở đâu, migration hay thêm route read media do Quân/Trường thống nhất trước code. Nếu nhóm chọn public ảnh Draft thay phương án trên thì cần ADR nêu rõ ngoại lệ và thông báo editor, không ngầm chọn theo URL ngẫu nhiên.

### Checklist reviewer

- [ ] Quân xác nhận D03/D05 và P01–P07; không suy từ D04/D05 đã merge thành nghiệm thu.
- [ ] Việt đối chiếu editor/preview, PUT đầy đủ, Draft, Series owner/public, moderation revision và cảnh báo Tag đúng scope.
- [ ] Nguyên đối chiếu vote_score, predicate public và fixture tương tác; không đổi API vote/bookmark.
- [ ] Nguyên nhận đủ 18 operation/9 AC cho D12/T02; chốt version contract trước D14/T04/T07.
- [ ] U01 chỉ chuyển sang đủ đầu vào khi P07 được ghi thành cơ chế cụ thể và đồng bộ ADR/kiến trúc.

## Changes

- 03/12/2026: đặc tả bản nháp đủ 18 operation từ inventory SDD; nêu cụ thể schema/error/AC và đề xuất cần phê duyệt. Không đánh dấu endpoint đã triển khai hoặc thực thi ví dụ.
- 04/12/2026: đối chiếu ADR/D03/D04/D05 mới; bổ sung Admin đọc hidden Published, cảnh báo Tag không lộ count Draft, atomic revision/retry, upload ownership và bảng P01–P07. Vẫn là bản chờ review; không tự chọn public ảnh Draft hoặc xác nhận triển khai.
- 05/12/2026: đối chiếu D08 PR #6; bổ sung bảng bàn giao Q1–Q7, owner lookup bằng ID, memberships riêng owner và cache dữ liệu private; giữ 18 operation, chưa thêm public-profile API hoặc ghi P07 đã được duyệt.

## Viewer state khi đọc bài — PA03 v1.1

GET /articles/{slug} nhận optional JWT. User đã xác thực luôn nhận viewer_state của chính mình; không có vote là0, không bookmark làfalse. Guest nhận null. Không suy user_vote từ vote_score và không nhận user_id query để lấy lựa chọn của người khác. Response có JWT/private context dùng Cache-Control private,no-store; không dùng chung cache với Guest. Sau reload UI hydrate nút vote/bookmark trước thao tác; đổi tài khoản/đăng xuất xóa state cũ và tải lại. Ví dụ: A vote+1/saved=true rồi reload vẫn active; bấm lại Upvote gửi0; B/Guest không thấy state của A. Đây là bổ sung schema của operation A02, inventory vẫn30 operation thiết kế.
