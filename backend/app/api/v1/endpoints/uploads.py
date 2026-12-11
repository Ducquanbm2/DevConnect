import uuid

from fastapi import APIRouter, Depends, File, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.core.response import success_response
from app.db.session import get_db
from app.models.user import User
from app.services import media_service

router = APIRouter(tags=["Media"])


@router.post(
    "/uploads/images",
    status_code=status.HTTP_201_CREATED,
    summary="Upload ảnh Markdown/cover (US-06, NFR-05)",
)
async def upload_image(
    response: Response,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    uploaded = await media_service.upload_image(db, current_user, file)
    return success_response(
        data=uploaded.model_dump(mode="json"),
        message="Tải ảnh lên thành công.",
    )


@router.get(
    "/media/{media_id}",
    summary="Đọc tệp ảnh có kiểm soát quyền theo bài viết (D01-13)",
)
def read_media(
    media_id: uuid.UUID,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> Response:
    content, mime_type = media_service.get_authorized_media(
        db, media_id=media_id, current_user=current_user
    )
    return Response(
        content=content,
        media_type=mime_type,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )
