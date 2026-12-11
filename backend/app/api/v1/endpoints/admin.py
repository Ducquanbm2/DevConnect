from typing import Literal

from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.response import paginated_response, success_response
from app.db.session import get_db
from app.models.user import User
from app.schemas.admin import ModerationWriteRequest
from app.schemas.tag import TagWriteRequest
from app.services import admin_service

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/articles", summary="Danh sách bài PUBLISHED/HIDDEN cho Admin kiểm duyệt (US-09)")
def list_admin_articles(
    response: Response,
    visibility: Literal["visible", "hidden"] | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    items, total_items = admin_service.list_admin_articles(
        db, visibility=visibility, page=page, page_size=page_size
    )
    return paginated_response(items=items, page=page, page_size=page_size, total_items=total_items)


@router.patch(
    "/articles/{article_id}/moderation",
    summary="Ẩn, bỏ ẩn hoặc xóa bài viết vi phạm (US-09)",
)
def moderate_article(
    payload: ModerationWriteRequest,
    response: Response,
    article_id: int = Path(..., ge=1),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    data = admin_service.moderate_article(
        db, admin_user=admin, article_id=article_id, payload=payload
    )
    return success_response(data=data, message="Thao tác kiểm duyệt thành công.")


@router.post(
    "/tags",
    status_code=status.HTTP_201_CREATED,
    summary="Admin tạo Tag mới (US-10)",
)
def create_tag(
    payload: TagWriteRequest,
    response: Response,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    data = admin_service.create_tag(db, payload=payload)
    return success_response(data=data, message="Tạo Tag thành công.")


@router.put("/tags/{tag_id}", summary="Admin cập nhật Tag (US-10)")
def update_tag(
    payload: TagWriteRequest,
    response: Response,
    tag_id: int = Path(..., ge=1),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    data = admin_service.update_tag(db, tag_id=tag_id, payload=payload)
    return success_response(data=data, message="Cập nhật Tag thành công.")


@router.delete("/tags/{tag_id}", summary="Admin xóa Tag với xác nhận phạm vi kiểm duyệt (US-10)")
def delete_tag(
    response: Response,
    tag_id: int = Path(..., ge=1),
    confirm: bool = Query(default=False),
    expected_usage: int | None = Query(default=None, ge=0),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    data = admin_service.delete_tag(
        db, tag_id=tag_id, confirm=confirm, expected_usage=expected_usage
    )
    return success_response(data=data, message="Đã xóa Tag.")
