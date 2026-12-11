from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.response import paginated_response, success_response
from app.db.session import get_db
from app.models.user import User
from app.schemas.interaction import CommentCreateRequest
from app.services import interaction_service

router = APIRouter(tags=["Comments"])


@router.get(
    "/articles/{article_id}/comments",
    summary="Danh sách bình luận 2 cấp của bài viết (US-05)",
)
def list_comments(
    article_id: int = Path(..., ge=1),
    parent_id: int | None = Query(default=None, ge=1),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> dict:
    items, total_items = interaction_service.list_comments(
        db, article_id=article_id, parent_id=parent_id, page=page, page_size=page_size
    )
    return paginated_response(items=items, page=page, page_size=page_size, total_items=total_items)


@router.post(
    "/articles/{article_id}/comments",
    status_code=status.HTTP_201_CREATED,
    summary="Thêm bình luận gốc hoặc trả lời cấp 2 (US-05 / BR-06)",
)
def add_comment(
    payload: CommentCreateRequest,
    response: Response,
    article_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    data = interaction_service.add_comment(
        db, current_user=current_user, article_id=article_id, payload=payload
    )
    return success_response(data=data, message="Đã đăng bình luận.")


@router.delete(
    "/comments/{comment_id}",
    summary="Xóa mềm bình luận (chủ bình luận hoặc Admin - US-05)",
)
def delete_comment(
    response: Response,
    comment_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    data = interaction_service.delete_comment(
        db, current_user=current_user, comment_id=comment_id
    )
    return success_response(data=data, message="Đã xóa bình luận.")
