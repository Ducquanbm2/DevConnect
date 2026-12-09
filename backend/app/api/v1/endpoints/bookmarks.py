from fastapi import APIRouter, Depends, Path, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.response import paginated_response, success_response
from app.db.session import get_db
from app.models.user import User
from app.schemas.interaction import BookmarkWriteRequest
from app.services import interaction_service

router = APIRouter(tags=["Bookmarks"])


@router.get("/me/bookmarks", summary="Danh sách bài viết đã lưu cá nhân (US-03)")
def list_my_bookmarks(
    response: Response,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    items, total_items = interaction_service.list_my_bookmarks(
        db, current_user=current_user, page=page, page_size=page_size
    )
    return paginated_response(items=items, page=page, page_size=page_size, total_items=total_items)


@router.post(
    "/articles/{article_id}/bookmark",
    summary="Lưu hoặc bỏ lưu bài viết (US-03 / BR-05)",
)
def set_bookmark(
    payload: BookmarkWriteRequest,
    response: Response,
    article_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    data = interaction_service.set_bookmark(
        db, current_user=current_user, article_id=article_id, saved=payload.saved
    )
    return success_response(data=data, message="Cập nhật bookmark thành công.")
