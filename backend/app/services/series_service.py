import secrets
from typing import Literal

from slugify import slugify
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, ConflictError, ForbiddenError, NotFoundError
from app.models.article import Article
from app.models.series import Series, SeriesArticle
from app.models.user import User
from app.schemas.auth import AuthorSummary
from app.schemas.series import (
    SeriesNavigationItem,
    SeriesOwnerDetail,
    SeriesOwnerMember,
    SeriesPublicDetail,
    SeriesSummary,
    SeriesWriteRequest,
)
from app.services.article_service import build_article_summaries, public_article_filter


def _generate_series_slug(db: Session, title: str) -> str:
    base = slugify(title, max_length=240) or "series"
    candidate = base
    for attempt in range(10):
        exists = db.execute(select(Series.id).where(Series.slug == candidate)).scalar_one_or_none()
        if exists is None:
            return candidate
        suffix = secrets.token_hex(3 if attempt < 5 else 4)
        candidate = f"{base[:260]}-{suffix}"
    raise ConflictError(code="SLUG_CONFLICT", message="Không thể tạo slug duy nhất cho Series.")


def _article_state(article: Article) -> Literal["PUBLISHED", "DRAFT", "HIDDEN", "DELETED"]:
    if article.deleted_at is not None:
        return "DELETED"
    if article.status == "DRAFT":
        return "DRAFT"
    if article.is_hidden:
        return "HIDDEN"
    return "PUBLISHED"


def _build_series_detail(
    db: Session,
    series: Series,
    author: User,
    *,
    as_owner: bool,
) -> SeriesPublicDetail | SeriesOwnerDetail:
    member_rows = db.execute(
        select(SeriesArticle, Article, User)
        .join(Article, Article.id == SeriesArticle.article_id)
        .join(User, User.id == Article.author_id)
        .where(SeriesArticle.series_id == series.id)
        .order_by(SeriesArticle.position.asc(), Article.id.asc())
    ).all()

    public_rows = [
        (sa, art, u)
        for sa, art, u in member_rows
        if art.status == "PUBLISHED" and not art.is_hidden and art.deleted_at is None
    ]
    public_summaries = build_article_summaries(db, [(art, u) for _sa, art, u in public_rows])

    navigation: list[SeriesNavigationItem] = []
    for idx, (sa, art, _u) in enumerate(public_rows):
        prev_slug = public_rows[idx - 1][1].slug if idx > 0 else None
        next_slug = public_rows[idx + 1][1].slug if idx + 1 < len(public_rows) else None
        navigation.append(
            SeriesNavigationItem(
                article_id=art.id,
                position=sa.position,
                previous_slug=prev_slug,
                next_slug=next_slug,
            )
        )

    base_payload = dict(
        id=series.id,
        title=series.title,
        slug=series.slug,
        description=series.description,
        author=AuthorSummary.model_validate(author),
        article_count=len(member_rows) if as_owner else len(public_summaries),
        created_at=series.created_at,
        updated_at=series.updated_at,
        articles=public_summaries,
        navigation=navigation,
    )

    if not as_owner:
        return SeriesPublicDetail(**base_payload)

    non_deleted_rows = [(art, u) for _sa, art, u in member_rows if art.deleted_at is None]
    non_deleted_summaries = {
        s.id: s for s in build_article_summaries(db, non_deleted_rows)
    }

    memberships: list[SeriesOwnerMember] = []
    article_ids: list[int] = []
    for sa, art, _u in member_rows:
        article_ids.append(art.id)
        state = _article_state(art)
        memberships.append(
            SeriesOwnerMember(
                article_id=art.id,
                position=sa.position,
                state=state,
                article=None if state == "DELETED" else non_deleted_summaries.get(art.id),
            )
        )

    return SeriesOwnerDetail(
        **base_payload,
        article_ids=article_ids,
        memberships=memberships,
    )


def _validate_series_articles(
    db: Session,
    *,
    owner_id: int,
    article_ids: list[int],
    existing_member_ids: set[int],
) -> None:
    if len(set(article_ids)) != len(article_ids):
        raise AppError(
            code="SERIES_DUPLICATE_ARTICLE",
            message="Danh sách bài viết trong Series không được trùng lặp.",
            status_code=422,
        )
    if not article_ids:
        return

    articles = (
        db.execute(select(Article).where(Article.id.in_(article_ids))).scalars().all()
    )
    article_map = {art.id: art for art in articles}

    for aid in article_ids:
        art = article_map.get(aid)
        if art is None:
            raise AppError(
                code="SERIES_ARTICLE_INVALID",
                message="Bài viết được chọn không tồn tại.",
                status_code=422,
            )
        if art.author_id != owner_id:
            raise ForbiddenError(
                code="SERIES_ARTICLE_FORBIDDEN",
                message="Series chỉ được chứa bài viết thuộc quyền sở hữu của bạn.",
            )
        if aid in existing_member_ids:
            # ADR D01-06: existing memberships turned DRAFT/HIDDEN/DELETED can stay on reorder
            continue
        if art.status != "PUBLISHED" or art.is_hidden or art.deleted_at is not None:
            raise AppError(
                code="SERIES_ARTICLE_INVALID",
                message="Chỉ có thể thêm bài viết đã xuất bản và đang hiển thị vào Series.",
                status_code=422,
            )


def list_series(
    db: Session,
    *,
    scope: Literal["public", "mine"],
    current_user: User | None,
    series_id: int | None = None,
    page: int = 1,
    page_size: int = 10,
) -> tuple[list[dict], int]:
    if scope == "mine":
        if current_user is None:
            raise AppError(
                code="UNAUTHORIZED",
                message="Vui lòng đăng nhập để xem Series của bạn.",
                status_code=401,
            )
        stmt = (
            select(Series, User)
            .join(User, User.id == Series.author_id)
            .where(Series.author_id == current_user.id)
        )
        count_stmt = select(func.count()).select_from(Series).where(
            Series.author_id == current_user.id
        )
        if series_id is not None:
            stmt = stmt.where(Series.id == series_id)
            count_stmt = count_stmt.where(Series.id == series_id)
    else:
        public_series_ids = (
            select(SeriesArticle.series_id)
            .join(Article, Article.id == SeriesArticle.article_id)
            .where(public_article_filter())
            .distinct()
        )
        stmt = (
            select(Series, User)
            .join(User, User.id == Series.author_id)
            .where(Series.id.in_(public_series_ids))
        )
        count_stmt = select(func.count()).select_from(Series).where(
            Series.id.in_(public_series_ids)
        )
        if series_id is not None:
            stmt = stmt.where(Series.id == series_id)
            count_stmt = count_stmt.where(Series.id == series_id)

    total_items = db.execute(count_stmt).scalar_one()
    offset = (page - 1) * page_size
    rows = db.execute(
        stmt.order_by(Series.created_at.desc(), Series.id.desc())
        .offset(offset)
        .limit(page_size)
    ).all()

    series_ids = [s.id for s, _ in rows]
    counts_map: dict[int, int] = {}
    if series_ids:
        if scope == "mine":
            count_rows = db.execute(
                select(SeriesArticle.series_id, func.count())
                .where(SeriesArticle.series_id.in_(series_ids))
                .group_by(SeriesArticle.series_id)
            ).all()
        else:
            count_rows = db.execute(
                select(SeriesArticle.series_id, func.count())
                .join(Article, Article.id == SeriesArticle.article_id)
                .where(
                    SeriesArticle.series_id.in_(series_ids),
                    public_article_filter(),
                )
                .group_by(SeriesArticle.series_id)
            ).all()
        counts_map = {sid: int(cnt) for sid, cnt in count_rows}

    items = [
        SeriesSummary(
            id=s.id,
            title=s.title,
            slug=s.slug,
            description=s.description,
            author=AuthorSummary.model_validate(u),
            article_count=counts_map.get(s.id, 0),
            created_at=s.created_at,
            updated_at=s.updated_at,
        ).model_dump(mode="json")
        for s, u in rows
    ]
    return items, int(total_items)


def get_series_by_slug(
    db: Session, *, slug: str, current_user: User | None
) -> tuple[dict, bool]:
    row = db.execute(
        select(Series, User)
        .join(User, User.id == Series.author_id)
        .where(Series.slug == slug)
    ).first()
    if row is None:
        raise NotFoundError(code="SERIES_NOT_FOUND", message="Không tìm thấy Series.")

    series, author = row
    is_owner = current_user is not None and current_user.id == series.author_id
    detail = _build_series_detail(db, series, author, as_owner=is_owner)

    if not is_owner and len(detail.articles) == 0:
        raise NotFoundError(code="SERIES_NOT_FOUND", message="Không tìm thấy Series.")

    return detail.model_dump(mode="json"), is_owner


def create_series(
    db: Session, *, current_user: User, payload: SeriesWriteRequest
) -> dict:
    _validate_series_articles(
        db,
        owner_id=current_user.id,
        article_ids=payload.article_ids,
        existing_member_ids=set(),
    )
    slug = _generate_series_slug(db, payload.title)
    series = Series(
        author_id=current_user.id,
        title=payload.title,
        slug=slug,
        description=payload.description,
    )
    try:
        db.add(series)
        db.flush()
        for pos, aid in enumerate(payload.article_ids, start=1):
            db.add(SeriesArticle(series_id=series.id, article_id=aid, position=pos))
        db.commit()
    except AppError:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            code="SERIES_CONFLICT", message="Không thể tạo Series do xung đột dữ liệu."
        ) from exc

    db.refresh(series)
    return _build_series_detail(db, series, current_user, as_owner=True).model_dump(mode="json")


def update_series(
    db: Session,
    *,
    current_user: User,
    series_id: int,
    payload: SeriesWriteRequest,
) -> dict:
    series = db.execute(
        select(Series).where(Series.id == series_id).with_for_update()
    ).scalar_one_or_none()
    if series is None:
        raise NotFoundError(code="SERIES_NOT_FOUND", message="Không tìm thấy Series.")

    if series.author_id != current_user.id:
        raise ForbiddenError(
            code="FORBIDDEN", message="Bạn không có quyền chỉnh sửa Series này."
        )

    existing_ids = set(
        db.execute(
            select(SeriesArticle.article_id).where(SeriesArticle.series_id == series.id)
        )
        .scalars()
        .all()
    )
    _validate_series_articles(
        db,
        owner_id=current_user.id,
        article_ids=payload.article_ids,
        existing_member_ids=existing_ids,
    )

    series.title = payload.title
    series.description = payload.description
    try:
        db.add(series)
        db.query(SeriesArticle).filter(SeriesArticle.series_id == series.id).delete()
        db.flush()
        for pos, aid in enumerate(payload.article_ids, start=1):
            db.add(SeriesArticle(series_id=series.id, article_id=aid, position=pos))
        db.commit()
    except AppError:
        db.rollback()
        raise

    db.refresh(series)
    return _build_series_detail(db, series, current_user, as_owner=True).model_dump(mode="json")


def delete_series(
    db: Session, *, current_user: User, series_id: int, confirm: bool
) -> dict:
    if not confirm:
        raise AppError(
            code="CONFIRMATION_REQUIRED",
            message="Cần xác nhận confirm=true để xóa Series.",
            status_code=422,
        )

    series = db.execute(
        select(Series).where(Series.id == series_id).with_for_update()
    ).scalar_one_or_none()
    if series is None:
        raise NotFoundError(code="SERIES_NOT_FOUND", message="Không tìm thấy Series.")

    if series.author_id != current_user.id:
        raise ForbiddenError(
            code="FORBIDDEN", message="Bạn không có quyền xóa Series này."
        )

    db.delete(series)
    db.commit()
    return {"id": series_id}
