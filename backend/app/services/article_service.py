import secrets
from datetime import UTC, datetime
from typing import Literal

from slugify import slugify
from sqlalchemy import Select, and_, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, ConflictError, ForbiddenError, NotFoundError
from app.core.markdown import render_safe_markdown
from app.models.article import Article
from app.models.bookmark import Bookmark
from app.models.series import Series, SeriesArticle
from app.models.tag import ArticleTag, Tag
from app.models.user import User
from app.models.vote import Vote
from app.schemas.article import (
    ArticleDeleteResult,
    ArticleDetail,
    ArticleSeriesNavItem,
    ArticleSummary,
    ArticleUpdateRequest,
    ArticleWriteRequest,
    ViewerState,
)
from app.schemas.auth import AuthorSummary
from app.schemas.tag import TagResponse
from app.services.media_service import bind_media_to_article


def public_article_filter():
    """BR-07 public visibility predicate."""
    return and_(
        Article.status == "PUBLISHED",
        Article.is_hidden.is_(False),
        Article.deleted_at.is_(None),
    )


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _generate_unique_slug(db: Session, title: str) -> str:
    base = slugify(title, max_length=240) or "article"
    candidate = base
    for attempt in range(10):
        exists = db.execute(
            select(Article.id).where(Article.slug == candidate)
        ).scalar_one_or_none()
        if exists is None:
            return candidate
        suffix = secrets.token_hex(3 if attempt < 5 else 4)
        candidate = f"{base[:260]}-{suffix}"
    raise ConflictError(code="SLUG_CONFLICT", message="Không thể tạo slug duy nhất cho bài viết.")


def _load_article_relations(
    db: Session, article_ids: list[int]
) -> tuple[dict[int, list[TagResponse]], dict[int, int]]:
    if not article_ids:
        return {}, {}

    tag_rows = db.execute(
        select(ArticleTag.article_id, Tag)
        .join(Tag, Tag.id == ArticleTag.tag_id)
        .where(ArticleTag.article_id.in_(article_ids))
        .order_by(Tag.normalized_name.asc(), Tag.id.asc())
    ).all()
    tags_map: dict[int, list[TagResponse]] = {aid: [] for aid in article_ids}
    for aid, tag in tag_rows:
        tags_map.setdefault(aid, []).append(TagResponse.model_validate(tag))

    vote_rows = db.execute(
        select(Vote.article_id, func.coalesce(func.sum(Vote.value), 0))
        .where(Vote.article_id.in_(article_ids))
        .group_by(Vote.article_id)
    ).all()
    scores_map: dict[int, int] = {aid: int(score) for aid, score in vote_rows}
    return tags_map, scores_map


def build_article_summaries(
    db: Session, rows: list[tuple[Article, User]]
) -> list[ArticleSummary]:
    article_ids = [article.id for article, _ in rows]
    tags_map, scores_map = _load_article_relations(db, article_ids)
    summaries: list[ArticleSummary] = []
    for article, author in rows:
        summaries.append(
            ArticleSummary(
                id=article.id,
                title=article.title,
                slug=article.slug,
                summary=article.summary,
                cover_image_url=article.cover_image_url,
                author=AuthorSummary.model_validate(author),
                tags=tags_map.get(article.id, []),
                status=article.status,  # type: ignore[arg-type]
                is_hidden=article.is_hidden,
                view_count=article.view_count,
                vote_score=scores_map.get(article.id, 0),
                published_at=article.published_at,
                created_at=article.created_at,
                updated_at=article.updated_at,
            )
        )
    return summaries


def _get_public_series_navigation(db: Session, article_id: int) -> ArticleSeriesNavItem | None:
    membership = db.execute(
        select(SeriesArticle, Series)
        .join(Series, Series.id == SeriesArticle.series_id)
        .where(SeriesArticle.article_id == article_id)
        .order_by(Series.id.asc())
    ).first()
    if membership is None:
        return None
    _sa, series = membership
    public_members = db.execute(
        select(SeriesArticle.position, Article.id, Article.slug, Article.title)
        .join(Article, Article.id == SeriesArticle.article_id)
        .where(
            SeriesArticle.series_id == series.id,
            public_article_filter(),
        )
        .order_by(SeriesArticle.position.asc(), Article.id.asc())
    ).all()
    for idx, (pos, aid, _slug, _title) in enumerate(public_members):
        if aid == article_id:
            prev_item = public_members[idx - 1] if idx > 0 else None
            next_item = public_members[idx + 1] if idx + 1 < len(public_members) else None
            return ArticleSeriesNavItem(
                series_id=series.id,
                series_title=series.title,
                series_slug=series.slug,
                position=pos,
                previous_slug=prev_item[2] if prev_item else None,
                previous_title=prev_item[3] if prev_item else None,
                next_slug=next_item[2] if next_item else None,
                next_title=next_item[3] if next_item else None,
            )
    return None


def _build_article_detail(
    db: Session,
    article: Article,
    author: User,
    current_user: User | None,
    *,
    include_deleted_at: bool = False,
) -> ArticleDetail:
    summary = build_article_summaries(db, [(article, author)])[0]
    viewer_state: ViewerState | None = None
    if current_user is not None:
        vote_val = db.execute(
            select(Vote.value).where(
                Vote.user_id == current_user.id,
                Vote.article_id == article.id,
            )
        ).scalar_one_or_none()
        saved_id = db.execute(
            select(Bookmark.id).where(
                Bookmark.user_id == current_user.id,
                Bookmark.article_id == article.id,
            )
        ).scalar_one_or_none()
        viewer_state = ViewerState(
            user_vote=vote_val if vote_val in (-1, 1) else 0,  # type: ignore[arg-type]
            saved=saved_id is not None,
        )

    series_nav = (
        _get_public_series_navigation(db, article.id)
        if article.status == "PUBLISHED" and not article.is_hidden and article.deleted_at is None
        else None
    )

    return ArticleDetail(
        **summary.model_dump(),
        content_markdown=article.content_markdown,
        content_html=render_safe_markdown(article.content_markdown),
        viewer_state=viewer_state,
        deleted_at=article.deleted_at if include_deleted_at else None,
        series_navigation=series_nav,
    )


def _validate_and_attach_tags(db: Session, article_id: int, tag_ids: list[int]) -> None:
    if len(tag_ids) > 5:
        raise AppError(
            code="TAG_LIMIT_EXCEEDED",
            message="Mỗi bài viết chỉ được gắn tối đa 5 Tag.",
            status_code=422,
        )
    if len(set(tag_ids)) != len(tag_ids):
        raise AppError(
            code="TAG_IDS_DUPLICATE",
            message="Danh sách Tag không được chứa ID trùng lặp.",
            status_code=422,
        )

    db.query(ArticleTag).filter(ArticleTag.article_id == article_id).delete()
    if not tag_ids:
        return

    found_tags = (
        db.execute(
            select(Tag.id).where(Tag.id.in_(tag_ids)).order_by(Tag.id.asc()).with_for_update()
        )
        .scalars()
        .all()
    )
    if len(found_tags) != len(tag_ids):
        raise AppError(
            code="TAG_NOT_FOUND",
            message="Một hoặc nhiều Tag được chọn không tồn tại.",
            status_code=422,
        )

    for tid in tag_ids:
        db.add(ArticleTag(article_id=article_id, tag_id=tid))


def _validate_publish_requirements(title: str, content_markdown: str, status: str) -> None:
    if status == "PUBLISHED":
        if not title.strip() or not content_markdown.strip():
            raise AppError(
                code="PUBLISH_CONTENT_REQUIRED",
                message="Bài viết xuất bản phải có tiêu đề và nội dung.",
                status_code=422,
            )


def list_public_articles(
    db: Session,
    *,
    q: str = "",
    tag_slug: str | None = None,
    page: int = 1,
    page_size: int = 10,
) -> tuple[list[dict], int]:
    base_stmt: Select = (
        select(Article, User)
        .join(User, User.id == Article.author_id)
        .where(public_article_filter())
    )
    count_stmt = select(func.count(func.distinct(Article.id))).select_from(Article).where(
        public_article_filter()
    )

    cleaned_q = q.strip()
    if cleaned_q:
        escaped = _escape_like(cleaned_q)
        pattern = f"%{escaped}%"
        base_stmt = base_stmt.where(Article.title.ilike(pattern, escape="\\"))
        count_stmt = count_stmt.where(Article.title.ilike(pattern, escape="\\"))

    if tag_slug:
        cleaned_tag = tag_slug.strip().lower()
        tag_subquery = (
            select(ArticleTag.article_id)
            .join(Tag, Tag.id == ArticleTag.tag_id)
            .where(Tag.slug == cleaned_tag)
        )
        base_stmt = base_stmt.where(Article.id.in_(tag_subquery))
        count_stmt = count_stmt.where(Article.id.in_(tag_subquery))

    total_items = db.execute(count_stmt).scalar_one()
    offset = (page - 1) * page_size
    rows = db.execute(
        base_stmt.order_by(Article.published_at.desc(), Article.id.desc())
        .offset(offset)
        .limit(page_size)
    ).all()
    summaries = build_article_summaries(db, [(a, u) for a, u in rows])
    return [item.model_dump(mode="json") for item in summaries], int(total_items)


def get_article_by_slug(
    db: Session, *, slug: str, current_user: User | None
) -> dict:
    row = db.execute(
        select(Article, User)
        .join(User, User.id == Article.author_id)
        .where(Article.slug == slug)
    ).first()
    if row is None:
        raise NotFoundError(code="ARTICLE_NOT_FOUND", message="Không tìm thấy bài viết.")

    article, author = row
    if article.deleted_at is not None:
        raise NotFoundError(code="ARTICLE_NOT_FOUND", message="Không tìm thấy bài viết.")

    is_owner = current_user is not None and current_user.id == article.author_id
    is_admin = current_user is not None and current_user.role == "ADMIN"

    if article.status == "DRAFT":
        # BR-03 & D01-01: Draft is visible ONLY to owner; Admin gets 404
        if not is_owner:
            raise NotFoundError(code="ARTICLE_NOT_FOUND", message="Không tìm thấy bài viết.")
    elif article.is_hidden:
        # Hidden published article is visible to owner or Admin
        if not (is_owner or is_admin):
            raise NotFoundError(code="ARTICLE_NOT_FOUND", message="Không tìm thấy bài viết.")

    detail = _build_article_detail(db, article, author, current_user)
    return detail.model_dump(mode="json")


def create_article(
    db: Session, *, current_user: User, payload: ArticleWriteRequest
) -> dict:
    _validate_publish_requirements(payload.title, payload.content_markdown, payload.status)
    slug = _generate_unique_slug(db, payload.title)
    now = datetime.now(UTC)

    article = Article(
        author_id=current_user.id,
        title=payload.title,
        slug=slug,
        summary=payload.summary,
        content_markdown=payload.content_markdown,
        cover_image_url=payload.cover_image_url,
        status=payload.status,
        is_hidden=False,
        view_count=0,
        published_at=now if payload.status == "PUBLISHED" else None,
    )
    try:
        db.add(article)
        db.flush()
        _validate_and_attach_tags(db, article.id, payload.tag_ids)
        bind_media_to_article(
            db,
            owner_id=current_user.id,
            article_id=article.id,
            cover_image_url=payload.cover_image_url,
            content_markdown=payload.content_markdown,
        )
        db.commit()
    except AppError:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            code="SLUG_CONFLICT", message="Không thể lưu bài viết do xung đột dữ liệu."
        ) from exc

    db.refresh(article)
    detail = _build_article_detail(db, article, current_user, current_user)
    return detail.model_dump(mode="json")


def update_article(
    db: Session,
    *,
    current_user: User,
    article_id: int,
    payload: ArticleUpdateRequest,
) -> dict:
    article = db.execute(
        select(Article).where(Article.id == article_id).with_for_update()
    ).scalar_one_or_none()
    if article is None or article.deleted_at is not None:
        raise NotFoundError(code="ARTICLE_NOT_FOUND", message="Không tìm thấy bài viết.")

    # BR-02: Only owner can update (even Admin is forbidden)
    if article.author_id != current_user.id:
        raise ForbiddenError(
            code="FORBIDDEN", message="Bạn không có quyền chỉnh sửa bài viết này."
        )

    _validate_publish_requirements(payload.title, payload.content_markdown, payload.status)

    article.title = payload.title
    article.summary = payload.summary
    article.content_markdown = payload.content_markdown
    article.cover_image_url = payload.cover_image_url
    article.status = payload.status
    if payload.status == "PUBLISHED" and article.published_at is None:
        article.published_at = datetime.now(UTC)

    try:
        db.add(article)
        db.flush()
        _validate_and_attach_tags(db, article.id, payload.tag_ids)
        bind_media_to_article(
            db,
            owner_id=current_user.id,
            article_id=article.id,
            cover_image_url=payload.cover_image_url,
            content_markdown=payload.content_markdown,
        )
        db.commit()
    except AppError:
        db.rollback()
        raise

    db.refresh(article)
    detail = _build_article_detail(db, article, current_user, current_user)
    return detail.model_dump(mode="json")


def delete_article(
    db: Session, *, current_user: User, article_id: int, confirm: bool
) -> dict:
    if not confirm:
        raise AppError(
            code="CONFIRMATION_REQUIRED",
            message="Cần xác nhận confirm=true để xóa bài viết.",
            status_code=422,
        )

    article = db.execute(
        select(Article).where(Article.id == article_id).with_for_update()
    ).scalar_one_or_none()
    if article is None or article.deleted_at is not None:
        raise NotFoundError(code="ARTICLE_NOT_FOUND", message="Không tìm thấy bài viết.")

    if article.author_id != current_user.id:
        raise ForbiddenError(
            code="FORBIDDEN", message="Bạn không có quyền xóa bài viết này."
        )

    article.deleted_at = datetime.now(UTC)
    db.add(article)
    db.commit()
    db.refresh(article)
    return ArticleDeleteResult(id=article.id, deleted_at=article.deleted_at).model_dump(mode="json")


def list_my_articles(
    db: Session,
    *,
    current_user: User,
    status_filter: Literal["DRAFT", "PUBLISHED"] | None = None,
    article_id: int | None = None,
    q: str = "",
    exclude_hidden: bool = False,
    page: int = 1,
    page_size: int = 10,
) -> tuple[list[dict], int]:
    stmt = (
        select(Article, User)
        .join(User, User.id == Article.author_id)
        .where(
            Article.author_id == current_user.id,
            Article.deleted_at.is_(None),
        )
    )
    count_stmt = (
        select(func.count())
        .select_from(Article)
        .where(
            Article.author_id == current_user.id,
            Article.deleted_at.is_(None),
        )
    )

    if status_filter is not None:
        stmt = stmt.where(Article.status == status_filter)
        count_stmt = count_stmt.where(Article.status == status_filter)
    if article_id is not None:
        stmt = stmt.where(Article.id == article_id)
        count_stmt = count_stmt.where(Article.id == article_id)
    if exclude_hidden:
        stmt = stmt.where(Article.is_hidden.is_(False))
        count_stmt = count_stmt.where(Article.is_hidden.is_(False))
    cleaned_q = q.strip()
    if cleaned_q:
        escaped = _escape_like(cleaned_q)
        pattern = f"%{escaped}%"
        stmt = stmt.where(Article.title.ilike(pattern, escape="\\"))
        count_stmt = count_stmt.where(Article.title.ilike(pattern, escape="\\"))

    total_items = db.execute(count_stmt).scalar_one()
    offset = (page - 1) * page_size
    rows = db.execute(
        stmt.order_by(Article.updated_at.desc(), Article.id.desc())
        .offset(offset)
        .limit(page_size)
    ).all()
    summaries = build_article_summaries(db, [(a, u) for a, u in rows])
    return [item.model_dump(mode="json") for item in summaries], int(total_items)
