import secrets
from datetime import UTC, datetime
from typing import Literal

from slugify import slugify
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, ConflictError, NotFoundError
from app.core.logging import log_moderation_event
from app.models.article import Article
from app.models.tag import ArticleTag, Tag
from app.models.user import User
from app.schemas.admin import ModerationResult, ModerationWriteRequest
from app.schemas.tag import TagResponse, TagWriteRequest
from app.services.article_service import build_article_summaries


def _to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _generate_tag_slug(db: Session, name: str, *, exclude_id: int | None = None) -> str:
    base = slugify(name, max_length=68) or "tag"
    candidate = base
    for attempt in range(10):
        stmt = select(Tag.id).where(Tag.slug == candidate)
        if exclude_id is not None:
            stmt = stmt.where(Tag.id != exclude_id)
        if db.execute(stmt).scalar_one_or_none() is None:
            return candidate
        suffix = secrets.token_hex(3 if attempt < 5 else 4)
        candidate = f"{base[:68]}-{suffix}"
    raise ConflictError(code="SLUG_CONFLICT", message="Không thể tạo slug duy nhất cho Tag.")


def list_admin_articles(
    db: Session,
    *,
    visibility: Literal["visible", "hidden"] | None = None,
    page: int = 1,
    page_size: int = 10,
) -> tuple[list[dict], int]:
    """List only PUBLISHED, non-deleted articles for Admin moderation (D01-01: no Drafts)."""
    stmt = (
        select(Article, User)
        .join(User, User.id == Article.author_id)
        .where(
            Article.status == "PUBLISHED",
            Article.deleted_at.is_(None),
        )
    )
    count_stmt = (
        select(func.count())
        .select_from(Article)
        .where(
            Article.status == "PUBLISHED",
            Article.deleted_at.is_(None),
        )
    )

    if visibility == "visible":
        stmt = stmt.where(Article.is_hidden.is_(False))
        count_stmt = count_stmt.where(Article.is_hidden.is_(False))
    elif visibility == "hidden":
        stmt = stmt.where(Article.is_hidden.is_(True))
        count_stmt = count_stmt.where(Article.is_hidden.is_(True))

    total_items = db.execute(count_stmt).scalar_one()
    offset = (page - 1) * page_size
    rows = db.execute(
        stmt.order_by(Article.updated_at.desc(), Article.id.desc())
        .offset(offset)
        .limit(page_size)
    ).all()
    summaries = build_article_summaries(db, [(a, u) for a, u in rows])
    return [item.model_dump(mode="json") for item in summaries], int(total_items)


def moderate_article(
    db: Session,
    *,
    admin_user: User,
    article_id: int,
    payload: ModerationWriteRequest,
) -> dict:
    if payload.action == "delete" and not payload.confirm_delete:
        raise AppError(
            code="CONFIRMATION_REQUIRED",
            message="Cần xác nhận confirm_delete=true để xóa bài viết vi phạm.",
            status_code=422,
        )

    article = db.execute(
        select(Article).where(Article.id == article_id).with_for_update()
    ).scalar_one_or_none()
    if article is None or article.status != "PUBLISHED" or article.deleted_at is not None:
        raise NotFoundError(code="ARTICLE_NOT_FOUND", message="Không tìm thấy bài viết.")

    if _to_utc(article.updated_at) != _to_utc(payload.expected_updated_at):
        raise ConflictError(
            code="ARTICLE_STATE_CHANGED",
            message="Trạng thái bài viết đã thay đổi. Vui lòng tải lại trước khi thao tác.",
        )

    now = datetime.now(UTC)
    if payload.action == "hide":
        article.is_hidden = True
    elif payload.action == "unhide":
        article.is_hidden = False
    elif payload.action == "delete":
        article.deleted_at = now
    article.updated_at = now

    db.add(article)
    db.commit()
    db.refresh(article)

    log_moderation_event(
        actor_id=admin_user.id,
        actor_username=admin_user.username,
        target_article_id=article.id,
        action=payload.action,
        reason=payload.reason,
        result="success",
    )

    return ModerationResult(
        id=article.id,
        status=article.status,  # type: ignore[arg-type]
        is_hidden=article.is_hidden,
        deleted_at=article.deleted_at,
        updated_at=article.updated_at,
    ).model_dump(mode="json")


def create_tag(db: Session, *, payload: TagWriteRequest) -> dict:
    normalized = payload.name.strip().lower()
    existing = db.execute(
        select(Tag).where(Tag.normalized_name == normalized)
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError(
            code="TAG_NAME_EXISTS",
            message="Tên Tag đã tồn tại (không phân biệt hoa/thường).",
        )

    slug = _generate_tag_slug(db, payload.name)
    tag = Tag(
        name=payload.name.strip(),
        normalized_name=normalized,
        slug=slug,
        description=payload.description,
        color_hex=payload.color_hex,
    )
    db.add(tag)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            code="TAG_NAME_EXISTS",
            message="Tên Tag đã tồn tại (không phân biệt hoa/thường).",
        ) from exc
    db.refresh(tag)
    return TagResponse.model_validate(tag).model_dump(mode="json")


def update_tag(db: Session, *, tag_id: int, payload: TagWriteRequest) -> dict:
    tag = db.execute(select(Tag).where(Tag.id == tag_id).with_for_update()).scalar_one_or_none()
    if tag is None:
        raise NotFoundError(code="TAG_NOT_FOUND", message="Không tìm thấy Tag.")

    normalized = payload.name.strip().lower()
    conflict = db.execute(
        select(Tag).where(Tag.normalized_name == normalized, Tag.id != tag_id)
    ).scalar_one_or_none()
    if conflict is not None:
        raise ConflictError(
            code="TAG_NAME_EXISTS",
            message="Tên Tag đã tồn tại (không phân biệt hoa/thường).",
        )

    tag.name = payload.name.strip()
    tag.normalized_name = normalized
    tag.description = payload.description
    tag.color_hex = payload.color_hex

    db.add(tag)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            code="TAG_NAME_EXISTS",
            message="Tên Tag đã tồn tại (không phân biệt hoa/thường).",
        ) from exc
    db.refresh(tag)
    return TagResponse.model_validate(tag).model_dump(mode="json")


def delete_tag(
    db: Session,
    *,
    tag_id: int,
    confirm: bool,
    expected_usage: int | None,
) -> dict:
    """Two-phase tag deletion scoped to PUBLISHED non-deleted articles to prevent Draft leakage."""
    tag = db.execute(select(Tag).where(Tag.id == tag_id).with_for_update()).scalar_one_or_none()
    if tag is None:
        raise NotFoundError(code="TAG_NOT_FOUND", message="Không tìm thấy Tag.")

    usage_count = int(
        db.execute(
            select(func.count())
            .select_from(ArticleTag)
            .join(Article, Article.id == ArticleTag.article_id)
            .where(
                ArticleTag.tag_id == tag.id,
                Article.status == "PUBLISHED",
                Article.deleted_at.is_(None),
            )
        ).scalar_one()
    )

    if not confirm:
        raise AppError(
            code="TAG_DELETE_CONFIRMATION_REQUIRED",
            message=(
                f"Tag đang gắn với {usage_count} bài viết trong phạm vi kiểm duyệt. "
                "Vui lòng xác nhận để xóa."
            ),
            status_code=409,
            details={"tag_id": tag.id, "usage_count": usage_count},
        )

    if expected_usage is None:
        raise AppError(
            code="CONFIRMATION_REQUIRED",
            message="Cần truyền expected_usage khi xác nhận xóa Tag.",
            status_code=422,
        )

    if expected_usage != usage_count:
        raise AppError(
            code="TAG_USAGE_CHANGED",
            message="Số lượng bài viết gắn Tag trong phạm vi kiểm duyệt đã thay đổi.",
            status_code=409,
            details={"tag_id": tag.id, "usage_count": usage_count},
        )

    db.delete(tag)
    db.commit()
    return {"id": tag_id}
