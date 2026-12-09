from typing import Literal

from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.core.response import paginated_response, success_response
from app.db.session import get_db
from app.models.user import User
from app.schemas.series import SeriesWriteRequest
from app.services import series_service

router = APIRouter(prefix="/series", tags=["Series"])


@router.get("", summary="Danh sách Series công khai hoặc của tác giả (US-08)")
def list_series(
    response: Response,
    scope: Literal["public", "mine"] = Query(default="public"),
    series_id: int | None = Query(default=None, alias="id", ge=1),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict:
    if scope == "mine" or current_user is not None:
        response.headers["Cache-Control"] = "private, no-store"
    items, total_items = series_service.list_series(
        db,
        scope=scope,
        current_user=current_user,
        series_id=series_id,
        page=page,
        page_size=page_size,
    )
    return paginated_response(items=items, page=page, page_size=page_size, total_items=total_items)


@router.get("/{slug}", summary="Xem chi tiết Series (US-08)")
def get_series(
    response: Response,
    slug: str = Path(..., min_length=1, max_length=280),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict:
    data, is_owner = series_service.get_series_by_slug(
        db, slug=slug, current_user=current_user
    )
    if is_owner or current_user is not None:
        response.headers["Cache-Control"] = "private, no-store"
    return success_response(data=data, message="Lấy chi tiết Series thành công.")


@router.post("", status_code=status.HTTP_201_CREATED, summary="Tạo Series mới (US-08)")
def create_series(
    payload: SeriesWriteRequest,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    data = series_service.create_series(db, current_user=current_user, payload=payload)
    return success_response(data=data, message="Tạo Series thành công.")


@router.put("/{series_id}", summary="Cập nhật Series và sắp xếp thứ tự bài viết (US-08)")
def update_series(
    payload: SeriesWriteRequest,
    response: Response,
    series_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    data = series_service.update_series(
        db, current_user=current_user, series_id=series_id, payload=payload
    )
    return success_response(data=data, message="Cập nhật Series thành công.")


@router.delete("/{series_id}", summary="Xóa Series thuộc sở hữu (US-08)")
def delete_series(
    response: Response,
    series_id: int = Path(..., ge=1),
    confirm: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    data = series_service.delete_series(
        db, current_user=current_user, series_id=series_id, confirm=confirm
    )
    return success_response(data=data, message="Đã xóa Series.")
