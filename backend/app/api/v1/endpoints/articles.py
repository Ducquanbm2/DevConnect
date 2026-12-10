from typing import Literal

from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.core.response import paginated_response, success_response
from app.db.session import get_db
from app.models.user import User
from app.schemas.article import ArticleUpdateRequest, ArticleWriteRequest
from app.services import article_service

router = APIRouter(tags=["Articles"])


@router.get("/articles", summary="Danh sách bài viết công khai, tìm kiếm & lọc Tag (US-01, US-02)")
def list_articles(
    q: str = Query(default="", max_length=255),
    tag: str | None = Query(default=None, max_length=80),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> dict:
    items, total_items = article_service.list_public_articles(
        db, q=q, tag_slug=tag, page=page, page_size=page_size
    )
    return paginated_response(items=items, page=page, page_size=page_size, total_items=total_items)


@router.get("/me/articles", summary="Danh sách bài viết của tác giả hiện tại (US-07)")
def list_my_articles(
    response: Response,
    status_filter: Literal["DRAFT", "PUBLISHED"] | None = Query(default=None, alias="status"),
    article_id: int | None = Query(default=None, alias="id", ge=1),
    q: str = Query(default="", max_length=255),
    exclude_hidden: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    items, total_items = article_service.list_my_articles(
        db,
        current_user=current_user,
        status_filter=status_filter,
        article_id=article_id,
        q=q,
        exclude_hidden=exclude_hidden,
        page=page,
        page_size=page_size,
    )
    return paginated_response(items=items, page=page, page_size=page_size, total_items=total_items)


@router.get("/articles/{slug}", summary="Xem chi tiết bài viết (US-01)")
def get_article(
    response: Response,
    slug: str = Path(..., min_length=1, max_length=280),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict:
    if current_user is not None:
        response.headers["Cache-Control"] = "private, no-store"
    data = article_service.get_article_by_slug(db, slug=slug, current_user=current_user)
    return success_response(data=data, message="Lấy chi tiết bài viết thành công.")


@router.post(
    "/articles",
    status_code=status.HTTP_201_CREATED,
    summary="Tạo bài viết mới (US-06, US-07)",
)
def create_article(
    payload: ArticleWriteRequest,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    data = article_service.create_article(db, current_user=current_user, payload=payload)
    return success_response(data=data, message="Tạo bài viết thành công.")


@router.put("/articles/{article_id}", summary="Cập nhật bài viết thuộc sở hữu (US-07)")
def update_article(
    payload: ArticleUpdateRequest,
    response: Response,
    article_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    data = article_service.update_article(
        db, current_user=current_user, article_id=article_id, payload=payload
    )
    return success_response(data=data, message="Cập nhật bài viết thành công.")


@router.delete("/articles/{article_id}", summary="Xóa mềm bài viết thuộc sở hữu (US-07)")
def delete_article(
    response: Response,
    article_id: int = Path(..., ge=1),
    confirm: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    data = article_service.delete_article(
        db, current_user=current_user, article_id=article_id, confirm=confirm
    )
    return success_response(data=data, message="Đã xóa bài viết.")
