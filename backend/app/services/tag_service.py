from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.tag import Tag
from app.schemas.tag import TagResponse


def list_public_tags(
    db: Session, *, page: int = 1, page_size: int = 10
) -> tuple[list[dict], int]:
    """List tags paginated without exposing private article counts (G01)."""
    total_items = db.execute(select(func.count()).select_from(Tag)).scalar_one()
    offset = (page - 1) * page_size
    tags = (
        db.execute(
            select(Tag)
            .order_by(Tag.normalized_name.asc(), Tag.id.asc())
            .offset(offset)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    items = [TagResponse.model_validate(tag).model_dump(mode="json") for tag in tags]
    return items, total_items
