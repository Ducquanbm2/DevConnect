# D10 — Bàn giao API nội dung cho D08/T06/T08

Người chuẩn bị: Trần Nhật Trường. Ngày: 05/12/2026. Contract: [content-contract.md](content-contract.md). Nguồn UI: [D08 PR #6](https://github.com/Ducquanbm2/DevConnect/pull/6), snapshot [dc66176](https://github.com/Ducquanbm2/DevConnect/blob/dc66176ea6b6cd38249ea938d91a722c073c6fd2/docs/design/D08-ui-flow.md); develop vẫn `553eff1`.

Phạm vi: trả lời phần API của Trường để Việt/Nguyên tổng hợp thiết kế. Chưa thay reviewer D08 là Nguyên, chưa nghiệm thu D03/D05/D08/D10/D14 và không phải API đã chạy. Ví dụ đều là expected contract, không chứa token thật hoặc kết quả thực thi.

## 1. Trả lời Q1–Q7 của D08

| D08 | Phần xác nhận/đề xuất của Trường | Trạng thái và người cần quyết định |
|---|---|---|
| Q1 — Palette/phạm vi UI | D10 không cung cấp follow hoặc Admin users; frontend không gọi API giả cho các thao tác ngoài scope | Nguyên review UI; không phải quyết định backend mới |
| Q2 — Nhãn comment đã xóa | Theo ADR D01-03/D09, dùng “Bình luận đã bị xóa”; không dùng nội dung cũ làm placeholder | Nguyên xác nhận phần tương tác; Trường không đổi D09 |
| Q3 — Số bài của Tag | P04 đếm **Published chưa xóa, gồm cả hidden** thuộc phạm vi Admin; không phải chỉ bài public. Không đếm/tiết lộ Draft. G01 không có usage_count, vì vậy UI-15 chưa được giả định GET /tags trả cột Số bài | Việt sửa nhãn “Bài trong phạm vi kiểm duyệt”; Quân duyệt P04. Trước xóa dùng M05 confirm=false lấy count; nếu cần cột count toàn danh mục, phải thiết kế Admin read schema riêng trước T08 |
| Q4 — Hồ sơ công khai | 18 operation hiện tại không có GET /users/{username} hoặc author filter. AuthorSummary chỉ đủ hiển thị tác giả trên bài; không thể dùng GET /users/me cho hồ sơ user khác | Quân chốt mở rộng Auth/User + article author filter hoặc điều chỉnh UI-06. Không gọi route chưa có, không tự mở rộng scope/khẳng định UI-06 đã hoạt động |
| Q5 — Upload/ảnh Draft | D08 có nút upload và states; P07 chưa chốt ownership/read-serving/cache/cleanup. Random URL không đủ bảo vệ Draft. Client giữ nội dung khi lỗi, không gửi lại POST upload mù khi mất phản hồi | Quân/Việt/Trường chốt P07 trước U01/T04; placeholder thiết kế chưa chứng minh upload đã có |
| Q6 — Xem trước Draft | **Đồng ý về phía D10**: ByteMD preview tại UI-10 và preview từ Dashboard bằng A02 với JWT owner. Guest/B/Admin khác owner nhận 404. Không đưa JWT vào URL chia sẻ, không cache private response dùng chung | Việt dùng đúng role-aware fetch; Quân review version contract. Đây không phải approve toàn D08 hoặc đóng gate D01/D14 |
| Q7 — Hide/Delete | Hide đổi is_hidden và có thể unhide. Delete đặt deleted_at, không có restore endpoint trong v1.0 nhưng không xóa vật lý bản ghi/backup | Quân xác nhận copy UI; tránh câu “xóa vĩnh viễn khỏi hệ thống” khiến hiểu là hard delete |

## 2. Ánh xạ màn hình sang contract

| UI | API / dữ liệu cần dùng | Chú ý |
|---|---|---|
| UI-01/02 | A01 + G01; q/tag/page trên URL | Filter đổi đưa page về 1; iterate pagination Tag nếu hơn 10/50; không bỏ giới hạn max50 |
| UI-03 đọc/preview | A02 theo slug; response có id cho D09 interaction routes | Owner đọc Draft; Admin đọc hidden Published để moderation. Ma trận lỗi D08 phải thêm hai ngoại lệ này, không ghi mọi Hidden đều 404 |
| UI-09 dashboard | A06; mỗi item có id/slug/status/is_hidden | Không dùng public feed để tìm Draft, không đưa soft-deleted vào danh sách |
| UI-10 /editor/[id] | A06?id=id&page=1 → lấy slug → A02 → ArticleWrite → A04 | Không có GET /articles/{id} riêng. Route frontend theo id không đồng nghĩa backend detail cũng nhận id |
| UI-11 dashboard Series | S01?scope=mine | Bao gồm Series rỗng; guest thiếu token nhận 401 |
| UI-12 /dashboard/series/[id] | S01?scope=mine&id=id&page=1 → slug → S02 | memberships riêng owner hiển thị Draft/hidden đã có; nguồn thêm bài từ A06 status=PUBLISHED phải loại is_hidden=true |
| UI-13 Series public | S02 articles/navigation | Không dùng memberships của owner làm danh sách public; position có khoảng trống |
| UI-14 moderation | M01 → A02 bằng token Admin → M02 | Admin preview hidden Published không cấp quyền sửa nội dung A04; mọi hide/unhide/delete có reason và expected_updated_at |
| UI-15 tags | G01 + M03/M04; M05 hai pha | GET /tags chỉ Tag metadata. Count warning từ M05 ở đúng scope; response xóa chỉ id, không tổng link Draft |

Lookup bằng id là đề xuất mới trong D10, cần Quân/Việt review trước implementation. A06/S01 vẫn trả envelope phân trang; không khớp trả 200 data=[]/total_items=0; UI trình bày tài nguyên không khả dụng mà không suy ra owner khác. Khi thiếu/sai/hết hạn token thì xử lý 401 trước luồng private. Kết quả lookup và detail có thể thay đổi giữa hai request; A02/S02 vẫn phải tự kiểm quyền/visibility và UI xử lý 404 ở bước sau.

## 3. Ví dụ request và state cần giữ

### Mở editor Article và Series sau reload

```http
GET /api/v1/me/articles?id=42&page=1 HTTP/1.1
Authorization: Bearer <OWNER_TOKEN>
```

Khi có item id=42, lấy slug từ item rồi gọi A02 cùng JWT để lấy content_markdown. Rỗng không quét các trang khác. Nếu detail 404 do bị xóa/chuyển quyền truy cập, dừng tải editor. Với Series tương tự: GET /series?scope=mine&id=7&page=1 rồi GET /series/{slug} để lấy memberships/article_ids của chính owner.

### Lưu/đưa Article về Draft dùng PUT đầy đủ

```json
{
  "title": "Học FastAPI",
  "content_markdown": "# Mở đầu\nNội dung bài",
  "summary": "Ví dụ kỹ thuật",
  "cover_image_url": null,
  "status": "DRAFT",
  "tag_ids": [1, 2]
}
```

Không gửi riêng {status:DRAFT}: A04 là PUT thay thế, title/content/status bắt buộc; bỏ summary/cover/tag_ids sẽ về default. Dashboard cần tải owner detail trước khi dựng payload. Không cho server-only field như author_id/is_hidden/slug vào request. ArticleWriteResult có thể hiển thị trong Dashboard/preview ngay; khi lỗi giữ nguyên form để người dùng xử lý. A04 chưa có revision guard nên không cam kết tránh lost update giữa hai tab; nếu cần, nhóm bổ sung policy đồng thời trước khi mô tả UI có conflict detection.

### Giữ bài Draft trong Series khi reorder

Owner dùng memberships để dựng tất cả dòng; article_ids phản ánh toàn bộ liên kết đã lưu. Dòng state=DRAFT/HIDDEN dùng ArticleSummary thuộc owner, không biến thành public. state=DELETED có article=null, hiển thị nhãn không khả dụng và thao tác bỏ liên kết, không phục hồi nội dung đã xóa. Khi PUT gửi toàn bộ article_ids sau reorder; không chỉ gửi các bài đang public vì sẽ làm rơi membership Draft. Thêm mới chỉ từ bài public cùng owner, không dùng hidden hoặc soft-deleted.

### Xác nhận xóa Tag và revision moderation

1. M05 với confirm=false trả 409 TAG_DELETE_CONFIRMATION_REQUIRED cùng usage_count trong phạm vi Admin; UI mở dialog cảnh báo gỡ liên kết, giữ Article.
2. Sau xác nhận gửi confirm=true&expected_usage=<count>. Nếu TAG_USAGE_CHANGED, tải lại cảnh báo và yêu cầu xác nhận trên count mới; không tự xóa sau khi thay count.
3. M02 luôn gửi reason và expected_updated_at, delete thêm confirm_delete=true. Khi ARTICLE_STATE_CHANGED, tải lại revision rồi người dùng xác nhận lại; không tự retry hành động trên revision mới.

## 4. Checklist kiểm chứng tích hợp sau khi được duyệt

Các mục dưới đây là tiêu chí kiểm thử bàn giao, **chưa phải T11 đã duyệt/thực thi hoặc test case ID của matrix T02**.

- [ ] Reload editor Article/Series theo ID hoạt động với owner, kể cả Draft/Series rỗng; Guest/B không nhận private data.
- [ ] Dashboard đưa về Draft bằng PUT đầy đủ không làm mất summary/cover/tags; lỗi không xóa nội dung đang soạn.
- [ ] Owner preview Draft thành công; Guest/B/Admin khác owner 404, không lộ title/slug qua shared cache hoặc URL token.
- [ ] Admin mở hidden Published từ M01 được, User thường 404; Admin không sửa nội dung của owner.
- [ ] Series reorder giữ membership Draft/hidden, không thêm mới hidden; public navigation/count không chứa private membership.
- [ ] G01 không có usage_count; cảnh báo M05 tính Published chưa xóa gồm hidden, không lộ Draft và không trả removed_links private.
- [ ] Upload/preview không giả định ảnh Draft public; chỉ bật flow thật sau quyết định P07 và T03/T04 đủ điều kiện.
- [ ] D08 Q4 chưa chốt thì UI không gọi public-profile/author-filter API như tính năng đã được bàn giao.

## 5. Bàn giao cho người phụ trách

Trường đã chuẩn bị câu trả lời API và cập nhật D10; Việt/Nguyên có thể dùng tài liệu này làm đầu vào để chỉnh D08/D12. Quân review query id, memberships, scope count và các quyết định P01–P07 trước D14. Giữ nguyên owner/reviewer: Việt làm D08, Nguyên review D08; Trường không tự duyệt PR #6 hoặc sửa trực tiếp hai file D08 trong nhánh của Việt.

## PA03 v1.1 — hydrate tương tác sau reload

ArticleDetail có viewer_state: Guest=null, authenticated={user_vote:-1|0|1,saved:boolean}. Khởi tạo nút từ response này, không suy lựa chọn từ tổng vote_score hoặc giữ state qua đổi tài khoản. Bấm lại lựa chọn active gửi value=0. Dữ liệu có context JWT dùng private,no-store; logout/account switch xóa cache/state trước tải lại. Kiểm A vote/lưu→reload→hủy, rồi B/Guest không nhận state A.
