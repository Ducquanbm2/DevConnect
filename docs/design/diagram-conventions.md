# Quy ước sơ đồ PA03

Ngày đối chiếu:05/12/2026. Áp dụng cho12 sơ đồ trong báo cáo nộp và các bản SVG được build từ cùng nguồn.

## Nguồn chuẩn

1. [OMG UML2.5.1](https://www.omg.org/spec/UML/2.5.1/), specification formal/17-12-05: Dependency §7.7, Association §11.5, StateMachines §14, Interactions §17. Đây là chuẩn ngữ nghĩa UML; không gọi Crow’s Foot là UML.
2. Tài liệu renderer chính thức: [class](https://mermaid.js.org/syntax/classDiagram.html), [ERD](https://mermaid.js.org/syntax/entityRelationshipDiagram.html), [state](https://mermaid.js.org/syntax/stateDiagram.html), [sequence](https://mermaid.js.org/syntax/sequenceDiagram.html), [layout](https://mermaid.js.org/config/layouts.html).

## Ký hiệu

| Loại | Quy ước áp dụng | Không suy diễn |
|---|---|---|
| Quan niệm UML | Hộp thực thể/thuộc tính; association nét liền; bội số gần đúng đầu liên kết,0..1/1/0..*/0..5. Không vẽ navigation nếu không cần khẳng định hướng truy cập. | Không dùng mũi tên làm ownership; không dùng hình thoi nếu không có composition/aggregation được định nghĩa. |
| Lớp cài đặt | Dependency nét đứt, mũi tên mở từ thành phần dùng tới thành phần được dùng; operation trong ngăn lớp. | Router gọi Service không mặc nhiên là association bền vững. |
| ERD vật lý | Crow’s Foot: vòng tròn min0, vạch1, chân quạ max nhiều; hai đầu đều có min/max. Nét liền identifying khi FK tham gia PK của bảng con; nét đứt non-identifying khi PK độc lập. | NOT NULL quyết định min1, không quyết định identifying; cascade delete không tự biến FK thành PK. |
| State UML | Initial hình tròn đặc, final vòng tròn kép; cạnh có hướng và event [guard]. DraftHidden tách khỏi Draft để giữ bit kiểm duyệt qua publish/unpublish. | Không dùng một trạng thái Draft chung rồi ngầm xóa is_hidden. Deleted/final không quay lại initial của cùng instance. |
| Sequence UML | Lifeline dọc nét đứt, message theo thứ tự từ trên xuống; lời gọi đồng bộ nét liền/đầu kín, trả kết quả nét đứt/đầu mở; alt có guard và khung rõ. | Mũi tên trả không được dùng thay lời gọi; các participant Service không được mô tả là HTTP endpoint mới. |
| Kiến trúc/screen map | Hộp thành phần/màn hình và cạnh có nhãn HTTP/điều hướng; data store thể hiện riêng; cây phân rã phân biệt với pipeline. | Không gọi sơ đồ kiến trúc là UML activity hay DFD chuẩn khi không dùng bộ ký hiệu đó. |

## Kiểm15 quan hệ FK

Các liên kết identifying gồm Article→ArticleTag, Tag→ArticleTag, Series→SeriesArticle, Article→SeriesArticle:4 cạnh; PK ghép của bảng nối gồm FK. Mười một cạnh còn lại dùng nét đứt vì bảng con có id độc lập, gồm cả self-FK comments.parent_id và hai FK media_assets. Parent optional chỉ ở comments.parent_id và media_assets.article_id; các parent khác bắt buộc. Phía con luôn0..many, không giả định mọi User/Article/Tag phải có con.

Unique(user_id,article_id) của Vote/Bookmark được ghi như constraint riêng; hai đường1–many không thay uniqueness của cặp. FK parent_id không tự bảo vệ comment2 cấp/cùng Article; guard/service được đặc tả riêng.

## Bố cục đường nối

Theo yêu cầu trình bày của người dùng: connection dùng đoạn thẳng/vuông góc, không spline/Bézier; giữ nhãn bên ngoài node và giảm giao cắt. Đây là quy tắc bố cục của báo cáo, không phải tuyên bố UML bắt buộc mọi cạnh vuông góc. Hình tròn bội số, actor, initial/final và góc bo node vẫn được giữ đúng ký hiệu.

Renderer Mermaid12.4.1 được pin trong tools/pa03/package-lock.json. Dùng layered.edgeRouting=straight và lineHops=gap; ERD tương tác/vòng đời dùng grid.placements với curve=linear để giảm giao cắt; sequence.rightAngles=true giữ self-message vuông góc. Các cấu hình này có trong frontmatter nguồn, không hậu xử lý hình học SVG. Renderer/layout được pin trong công cụ build; không hậu xử lý biến đường cong thành các đoạn bất kỳ làm sai endpoint/marker. Bản MD giữ sơ đồ nguồn và cấu hình layout; SVG HTML được render từ đúng nguồn đó. Mỗi sơ đồ có title/description hoặc caption; kiểm bằng mắt ở kích thước đọc thực tế và dùng zoom khi cần. Khác biệt renderer Markdown bên ngoài được ghi rõ, HTML là bản trực quan offline đã kiểm.

## Cổng kiểm tra

- Parse đủ12 source; ERD khớp FK/PK/nullability; service edges đúng dependency; owner không có đường tới public từ Hidden qua DraftHidden.
- Không connection path Bézier, không marker/link bị mất, không duplicate SVG ID, không text bị cắt/đè node.
- Cả12 dialog mở/đóng bằng nút và Esc đều trả SVG/focus; baseline PASS, các mutation kiểm tra phải FAIL.
- Chỉ dùng PASS cho phần thực sự chạy; không coi số đếm sơ đồ hoặc endpoint thiết kế là chứng cứ correctness/runtime.
