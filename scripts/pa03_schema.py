"""Extract the core ORM declarations for the PA03 data dictionary without importing the app."""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MEANINGS = {
    'id': 'Định danh do server cấp; client không tự ghi.',
    'email': 'Email đăng nhập, trim/lower tại service; unique LOWER(email) trong thiết kế đích.',
    'username': 'Tên định danh hiển thị và đăng nhập hồ sơ; duy nhất.',
    'password_hash': 'Bản băm Argon2 có salt; không trả trong API hoặc log.',
    'full_name': 'Tên hiển thị, có thể không khai báo.',
    'bio': 'Giới thiệu cá nhân; hiển thị như văn bản an toàn.',
    'avatar_url': 'URL ảnh đại diện hợp lệ; không nhận đường dẫn filesystem.',
    'role': 'USER hoặc ADMIN; server/seed quản lý, không nhận từ đăng ký/profile.',
    'is_active': 'Chỉ tài khoản đang hoạt động được dùng endpoint bảo vệ.',
    'created_at': 'Thời điểm tạo; lưu timestamp có múi giờ.',
    'updated_at': 'Thời điểm cập nhật; SQLAlchemy onupdate=now(), không phải DB trigger.',
    'author_id': 'Chủ sở hữu, lấy từ current_user.id; không chuyển owner qua API.',
    'title': 'Tiêu đề; trim, không rỗng khi xuất bản hoặc tạo Series.',
    'slug': 'Đường dẫn duy nhất do server sinh; giữ ổn định khi đổi tiêu đề.',
    'summary': 'Tóm tắt bài viết; null nếu không có.',
    'content_markdown': 'Markdown gốc; render rồi sanitize HTML khi xuất dữ liệu.',
    'cover_image_url': 'Ảnh bìa; URL local cần kiểm quyền sở hữu media.',
    'status': 'DRAFT hoặc PUBLISHED; độc lập is_hidden và deleted_at.',
    'is_hidden': 'Cờ kiểm duyệt; chỉ Admin thay đổi, owner không tự gỡ.',
    'view_count': 'Số lượt xem do server quản lý; thiết kế CHECK >= 0.',
    'published_at': 'Thời điểm lần xuất bản đầu tiên; null khi chưa từng xuất bản.',
    'deleted_at': 'Thời điểm xóa mềm; null nghĩa chưa xóa; không có restore API v1.0.',
    'name': 'Tên nhãn hiển thị sau trim.',
    'normalized_name': 'trim(name).lower(); unique để chống trùng và race.',
    'description': 'Mô tả Tag hoặc Series, được kiểm giới hạn ở schema.',
    'color_hex': 'Màu hiển thị; API chỉ nhận #RRGGBB và chuẩn hóa chữ hoa.',
    'article_id': 'Bài viết liên quan; mọi truy vấn công khai kiểm visibility của bài.',
    'tag_id': 'Nhãn hệ thống tồn tại; xóa Tag chỉ xóa liên kết, không xóa bài.',
    'series_id': 'Series chứa bài; chủ Series quản lý toàn bộ thứ tự.',
    'position': 'Thứ tự dương trong Series; unique theo series_id.',
    'user_id': 'Người tương tác, lấy từ JWT; không nhận thay danh tính người khác.',
    'parent_id': 'null cho comment gốc; reply phải trỏ gốc còn sống, cùng bài.',
    'content': 'Văn bản thuần: trim, 1–2.000 ký tự; schema/service kiểm, không phải CHECK đã có.',
    'is_deleted': 'Logical delete comment: che nội dung/tác giả, giữ replies.',
    'value': 'DB chỉ lưu -1 hoặc +1; API value=0 là DELETE vote, không lưu 0.',
    'owner_id': 'Chủ sở hữu upload, lấy từ current_user.id; không nhận từ client.',
    'storage_key': 'Đường dẫn tương đối an toàn dưới upload root do server sinh.',
    'mime_type': 'MIME ảnh đã kiểm chứng (image/png, image/jpeg, image/webp).',
    'size_bytes': 'Dung lượng tệp đã kiểm tra giới hạn 5 MB.',
    'width': 'Chiều rộng ảnh (pixel > 0).',
    'height': 'Chiều cao ảnh (pixel > 0, tổng pixel <= 25.000.000).',
    'sha256': 'Mã băm SHA-256 đối chiếu toàn vẹn tệp ảnh.',
    'original_filename': 'Tên tệp gốc chỉ dùng làm metadata tham khảo.',
    'attached_at': 'Thời điểm gắn ảnh lần đầu vào bài viết.',
}
TABLE_NOTES = {
    'users': 'Unique email/username và CHECK role hiện có ở ORM. Unique functional LOWER(email), kiểm dữ liệu trùng sau normalize và guard secret production thuộc migration/implementation đích.',
    'articles': 'CHECK status và các index đơn hiện có. Predicate public: PUBLISHED AND NOT is_hidden AND deleted_at IS NULL. Max 5 tag, ownership, Published có nội dung do service. Bổ sung CHECK view_count >= 0 và index public tổng hợp ở migration đích.',
    'tags': 'Unique normalized_name/slug hiện có; schema/service thực thi trim/lower và regex màu. Không công bố số bài Draft qua count.',
    'article_tags': 'PK ghép (article_id, tag_id) ngăn cặp trùng; max 5 tag/article không được FK/PK tự bảo vệ nên cần service/transaction.',
    'series': 'Không có status/is_hidden/deleted_at. Xóa vật lý Series/link, giữ Article; Series không có bài public chỉ owner đọc được.',
    'series_articles': 'PK ghép (series_id, article_id), unique (series_id, position). CHECK position > 0 là thiết kế bổ sung. Service bảo đảm cùng owner, Published khi thêm mới và reorder nguyên tử.',
    'comments': 'FK tự tham chiếu không chặn cấp 3 hoặc cha khác bài. Service kiểm hai cấp/cùng bài/cha chưa xóa và logical delete; Admin được xóa nội dung vi phạm.',
    'votes': 'Unique (user_id, article_id), CHECK value IN (1,-1); score tính COALESCE(SUM(value),0), không lưu trùng trong articles.',
    'bookmarks': 'Unique (user_id, article_id); chỉ created_at vì quan hệ được tạo/xóa. GET danh sách cá nhân lọc metadata Article theo public predicate.',
}

def call_name(node):
    return ast.unparse(node.func).split('.')[-1] if isinstance(node, ast.Call) else ''


def literal_const(node):
    if isinstance(node, ast.Constant):
        return node.value
    if (
        isinstance(node, ast.UnaryOp)
        and isinstance(node.op, (ast.UAdd, ast.USub))
        and isinstance(node.operand, ast.Constant)
        and isinstance(node.operand.value, (int, float))
        and not isinstance(node.operand.value, bool)
    ):
        return node.operand.value if isinstance(node.op, ast.UAdd) else -node.operand.value
    raise TypeError(f'Expected AST literal, got {type(node).__name__}')


def format_default(node):
    if node is None:
        return '—'
    if isinstance(node, ast.Constant):
        if node.value is None:
            return '—'
        if isinstance(node.value, bool):
            return str(node.value).lower()
        return str(node.value)
    if (
        isinstance(node, ast.UnaryOp)
        and isinstance(node.op, (ast.UAdd, ast.USub))
        and isinstance(node.operand, ast.Constant)
        and isinstance(node.operand.value, (int, float))
        and not isinstance(node.operand.value, bool)
    ):
        return str(literal_const(node))
    if isinstance(node, ast.Call):
        fn = call_name(node)
        return 'now()' if fn == 'now' else (f'{fn}()' if fn else ast.unparse(node))
    if isinstance(node, ast.Attribute):
        return ast.unparse(node)
    if isinstance(node, ast.Name):
        return node.id
    raise TypeError(f'Unsupported default AST node: {type(node).__name__}')


def columns(cls):
    result = []
    for stmt in cls.body:
        if not isinstance(stmt, ast.AnnAssign) or call_name(stmt.value) != 'mapped_column':
            continue
        call = stmt.value
        kw = {k.arg: k.value for k in call.keywords}
        name = stmt.target.id
        annotation = ast.unparse(stmt.annotation)
        dtype = 'INTEGER' if 'int' in annotation else 'TEXT'
        for arg in call.args:
            if isinstance(arg, ast.Call) and call_name(arg) == 'String':
                dtype = f'VARCHAR({literal_const(arg.args[0])})'
            elif isinstance(arg, ast.Call) and call_name(arg) == 'DateTime':
                dtype = 'TIMESTAMPTZ'
            elif isinstance(arg, ast.Call) and call_name(arg) == 'Uuid':
                dtype = 'UUID'
            elif isinstance(arg, ast.Name):
                dtype = {
                    'Boolean': 'BOOLEAN',
                    'Text': 'TEXT',
                    'Integer': 'INTEGER',
                    'SmallInteger': 'SMALLINT',
                    'BigInteger': 'BIGINT',
                    'Uuid': 'UUID',
                }.get(arg.id, dtype)
        nullable = literal_const(kw['nullable']) if 'nullable' in kw else 'None' in annotation
        keys = []
        if 'primary_key' in kw and literal_const(kw['primary_key']): keys.append('PK')
        if 'unique' in kw and literal_const(kw['unique']): keys.append('Unique')
        if 'index' in kw and literal_const(kw['index']): keys.append('Index')
        fk = None
        for arg in call.args:
            if call_name(arg) == 'ForeignKey':
                fk = literal_const(arg.args[0])
                action = next(
                    (literal_const(k.value) for k in arg.keywords if k.arg == 'ondelete'),
                    'NO ACTION',
                )
                keys.append(f'FK {fk}; {action} vật lý')
        result.append({'name':name,'type':dtype,'nullable':nullable,'key':'; '.join(keys) or '—','default':f"{format_default(kw.get('default'))} / {format_default(kw.get('server_default'))}",'description':MEANINGS[name],'fk':fk})
    return result

def extract():
    mixin = next(n for n in ast.parse((ROOT/'backend/app/db/base.py').read_text()).body if isinstance(n,ast.ClassDef) and n.name=='TimestampMixin')
    tables=[]
    supplementary_tables=[]
    for path in sorted((ROOT/'backend/app/models').glob('*.py')):
        for cls in ast.parse(path.read_text()).body:
            if not isinstance(cls,ast.ClassDef):continue
            table = next((literal_const(n.value) for n in cls.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='__tablename__' for t in n.targets)),None)
            if table:
                cols=columns(cls)
                if any(isinstance(b,ast.Name) and b.id=='TimestampMixin' for b in cls.bases):cols+=columns(mixin)
                entry={'name':table,'columns':cols,'notes':TABLE_NOTES.get(table,'')}
                if table in TABLE_NOTES:
                    tables.append(entry)
                else:
                    supplementary_tables.append(entry)
    order=['users','articles','tags','article_tags','series','series_articles','comments','votes','bookmarks']
    tables.sort(key=lambda t:order.index(t['name']))
    assert len(tables)==9 and sum(len(t['columns']) for t in tables)==62
    assert sum(bool(c['fk']) for t in tables for c in t['columns'])==13
    media_table = next((t for t in supplementary_tables if t['name'] == 'media_assets'), None)
    assert media_table is not None and len(media_table['columns']) == 12
    assert sum(bool(c['fk']) for c in media_table['columns']) == 2
    assert any(c['name'] == 'id' and c['default'] == 'uuid.uuid4 / —' for c in media_table['columns'])
    lines=[]
    for i,t in enumerate(tables,1):
        lines.extend([f"### 4.2.{i}. Bảng {t['name']}",'', '| Thuộc tính | Kiểu PostgreSQL | NULL | Default App / DB | Khóa / index | Diễn giải |','|---|---|---|---|---|---|'])
        for c in t['columns']:
            lines.append(f"| `{c['name']}` | {c['type']} | {'Có' if c['nullable'] else 'Không'} | {c['default']} | {c['key']} | {c['description']} |")
        lines.extend(['',t['notes'],''])
    return {'tables':tables,'supplementary_tables':supplementary_tables,'markdown':'\n'.join(lines),'core_table_count':9,'core_column_count':62,'core_fk_count':13}

if __name__=='__main__':
    print(json.dumps(extract(),ensure_ascii=False))
