from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.response import paginated_response
from app.db.session import get_db
from app.services import tag_service

router = APIRouter(prefix="/tags", tags=["Tags"])


@router.get("", summary="Danh sách Tag công khai (US-02, US-10)")
def list_tags(
    q: str = Query(default="", max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> dict:
    items, total_items = tag_service.list_public_tags(
        db, q=q, page=page, page_size=page_size
    )
    return paginated_response(items=items, page=page, page_size=page_size, total_items=total_items)
