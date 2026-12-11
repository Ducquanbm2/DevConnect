import hashlib
import re
import uuid
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path

from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AppError, ForbiddenError, NotFoundError
from app.models.article import Article
from app.models.media import MediaAsset
from app.models.user import User
from app.schemas.media import UploadImageResponse

ALLOWED_MIME_TO_EXTS = {
    "image/png": {".png"},
    "image/jpeg": {".jpg", ".jpeg"},
    "image/webp": {".webp"},
}

MIME_TO_CANONICAL_EXT = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
}

PILLOW_FORMAT_TO_MIME = {
    "PNG": "image/png",
    "JPEG": "image/jpeg",
    "WEBP": "image/webp",
}

LOCAL_MEDIA_URL_RE = re.compile(
    r"/api/v1/media/([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})"
)


def _sanitize_original_filename(filename: str | None) -> str | None:
    if not filename:
        return None
    base = Path(filename).name
    cleaned = re.sub(r"[\x00-\x1f/\\]", "", base).strip()
    return cleaned[:255] or None


def extract_local_media_ids(
    cover_image_url: str | None, content_markdown: str
) -> list[uuid.UUID]:
    seen: list[uuid.UUID] = []
    seen_set: set[uuid.UUID] = set()
    for text in (cover_image_url or "", content_markdown or ""):
        for match in LOCAL_MEDIA_URL_RE.finditer(text):
            uid = uuid.UUID(match.group(1))
            if uid not in seen_set:
                seen_set.add(uid)
                seen.append(uid)
    return seen


def _resolve_storage_path(storage_key: str) -> Path:
    root = Path(settings.UPLOAD_DIR).resolve()
    target = (root / storage_key).resolve()
    if root != target and root not in target.parents:
        raise AppError(
            code="UPLOAD_STORAGE_ERROR",
            message="Đường dẫn lưu trữ không hợp lệ.",
            status_code=500,
        )
    return target


async def upload_image(db: Session, current_user: User, file: UploadFile) -> UploadImageResponse:
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    declared_mime = (file.content_type or "").split(";")[0].strip().lower()
    ext = Path(file.filename or "").suffix.lower()

    if declared_mime not in ALLOWED_MIME_TO_EXTS or ext not in ALLOWED_MIME_TO_EXTS[declared_mime]:
        raise AppError(
            code="IMAGE_TYPE_UNSUPPORTED",
            message="Chỉ hỗ trợ ảnh định dạng PNG, JPEG hoặc WebP.",
            status_code=415,
        )

    chunks: list[bytes] = []
    total_bytes = 0
    chunk_size = 64 * 1024
    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        total_bytes += len(chunk)
        if total_bytes > max_bytes:
            raise AppError(
                code="FILE_TOO_LARGE",
                message=f"Kích thước ảnh vượt quá giới hạn {settings.MAX_UPLOAD_SIZE_MB} MB.",
                status_code=413,
            )
        chunks.append(chunk)

    if total_bytes == 0:
        raise AppError(
            code="IMAGE_INVALID",
            message="Tệp ảnh rỗng hoặc không hợp lệ.",
            status_code=422,
        )

    raw_bytes = b"".join(chunks)

    previous_max = Image.MAX_IMAGE_PIXELS
    Image.MAX_IMAGE_PIXELS = settings.MAX_UPLOAD_PIXELS * 2
    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            img.verify()
        with Image.open(BytesIO(raw_bytes)) as img_decoded:
            img_decoded.load()
            detected_format = img_decoded.format
            width, height = img_decoded.size
    except (
        UnidentifiedImageError,
        Image.DecompressionBombError,
        OSError,
        ValueError,
        SyntaxError,
        EOFError,
    ) as exc:
        raise AppError(
            code="IMAGE_INVALID",
            message="Tệp tải lên không phải ảnh hợp lệ hoặc bị hỏng.",
            status_code=422,
        ) from exc
    finally:
        Image.MAX_IMAGE_PIXELS = previous_max

    if PILLOW_FORMAT_TO_MIME.get(detected_format or "") != declared_mime:
        raise AppError(
            code="IMAGE_INVALID",
            message="Nội dung tệp không khớp định dạng ảnh khai báo.",
            status_code=422,
        )

    if width <= 0 or height <= 0 or width * height > settings.MAX_UPLOAD_PIXELS:
        raise AppError(
            code="IMAGE_DIMENSIONS_EXCEEDED",
            message="Kích thước điểm ảnh vượt quá giới hạn cho phép.",
            status_code=422,
        )

    asset_id = uuid.uuid4()
    now = datetime.now(UTC)
    canonical_ext = MIME_TO_CANONICAL_EXT[declared_mime]
    storage_key = f"{now:%Y/%m}/{asset_id}{canonical_ext}"
    target_path = _resolve_storage_path(storage_key)

    try:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(raw_bytes)
    except OSError as exc:
        raise AppError(
            code="UPLOAD_STORAGE_ERROR",
            message="Không thể lưu tệp ảnh lên máy chủ.",
            status_code=500,
        ) from exc

    digest = hashlib.sha256(raw_bytes).hexdigest()
    asset = MediaAsset(
        id=asset_id,
        owner_id=current_user.id,
        article_id=None,
        storage_key=storage_key,
        mime_type=declared_mime,
        size_bytes=total_bytes,
        width=width,
        height=height,
        sha256=digest,
        original_filename=_sanitize_original_filename(file.filename),
    )
    db.add(asset)
    try:
        db.commit()
    except Exception as exc:
        db.rollback()
        target_path.unlink(missing_ok=True)
        raise AppError(
            code="UPLOAD_STORAGE_ERROR",
            message="Không thể ghi nhận thông tin ảnh.",
            status_code=500,
        ) from exc

    return UploadImageResponse(
        id=asset.id,
        url=f"/api/v1/media/{asset.id}",
        mime_type=declared_mime,  # type: ignore[arg-type]
        size_bytes=total_bytes,
        width=width,
        height=height,
    )


def bind_media_to_article(
    db: Session,
    *,
    owner_id: int,
    article_id: int,
    cover_image_url: str | None,
    content_markdown: str,
) -> None:
    """Validate and bind referenced local media URLs inside the caller's transaction."""
    media_ids = extract_local_media_ids(cover_image_url, content_markdown)
    if not media_ids:
        return

    assets = (
        db.execute(
            select(MediaAsset).where(MediaAsset.id.in_(media_ids)).with_for_update()
        )
        .scalars()
        .all()
    )
    asset_map = {asset.id: asset for asset in assets}
    now = datetime.now(UTC)

    for mid in media_ids:
        asset = asset_map.get(mid)
        if asset is None:
            raise AppError(
                code="MEDIA_NOT_FOUND",
                message="Ảnh đính kèm không tồn tại.",
                status_code=422,
            )
        if asset.owner_id != owner_id:
            raise ForbiddenError(
                code="MEDIA_FORBIDDEN",
                message="Bạn không có quyền sử dụng ảnh của người khác.",
            )
        if asset.article_id is not None and asset.article_id != article_id:
            raise AppError(
                code="MEDIA_ALREADY_ATTACHED",
                message="Ảnh đã được gắn vào một bài viết khác.",
                status_code=422,
            )
        if asset.article_id is None:
            asset.article_id = article_id
            asset.attached_at = now
            db.add(asset)


def get_authorized_media(
    db: Session, *, media_id: uuid.UUID, current_user: User | None
) -> tuple[bytes, str]:
    """Return image bytes & MIME after enforcing Draft/Hidden/Deleted visibility (D01-13)."""
    asset = db.execute(select(MediaAsset).where(MediaAsset.id == media_id)).scalar_one_or_none()
    if asset is None:
        raise NotFoundError(code="MEDIA_NOT_FOUND", message="Không tìm thấy tệp ảnh.")

    if asset.article_id is None:
        if current_user is None or current_user.id != asset.owner_id:
            raise NotFoundError(code="MEDIA_NOT_FOUND", message="Không tìm thấy tệp ảnh.")
    else:
        article = db.execute(
            select(Article).where(Article.id == asset.article_id)
        ).scalar_one_or_none()
        if article is None or article.deleted_at is not None:
            raise NotFoundError(code="MEDIA_NOT_FOUND", message="Không tìm thấy tệp ảnh.")
        if article.status == "DRAFT":
            if current_user is None or current_user.id != article.author_id:
                raise NotFoundError(code="MEDIA_NOT_FOUND", message="Không tìm thấy tệp ảnh.")
        elif article.is_hidden:
            if current_user is None or (
                current_user.id != article.author_id and current_user.role != "ADMIN"
            ):
                raise NotFoundError(code="MEDIA_NOT_FOUND", message="Không tìm thấy tệp ảnh.")

    path = _resolve_storage_path(asset.storage_key)
    if not path.is_file():
        raise NotFoundError(code="MEDIA_NOT_FOUND", message="Không tìm thấy tệp ảnh.")
    return path.read_bytes(), asset.mime_type
