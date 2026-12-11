from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.tag import Tag
from app.schemas.tag import TagResponse


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_public_tags(
    db: Session, *, q: str = "", page: int = 1, page_size: int = 10
) -> tuple[list[dict], int]:
    """List paginated tags (optionally filtered by q) without private article counts (G01)."""
    stmt = select(Tag)
    count_stmt = select(func.count()).select_from(Tag)

    cleaned_q = q.strip()
    if cleaned_q:
        escaped = _escape_like(cleaned_q)
        pattern = f"%{escaped}%"
        filter_expr = or_(
            Tag.normalized_name.ilike(pattern, escape="\\"),
            Tag.slug.ilike(pattern, escape="\\"),
        )
        stmt = stmt.where(filter_expr)
        count_stmt = count_stmt.where(filter_expr)

    total_items = db.execute(count_stmt).scalar_one()
    offset = (page - 1) * page_size
    tags = (
        db.execute(
            stmt.order_by(Tag.normalized_name.asc(), Tag.id.asc())
            .offset(offset)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    items = [TagResponse.model_validate(tag).model_dump(mode="json") for tag in tags]
    return items, total_items
