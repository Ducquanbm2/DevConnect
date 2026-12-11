from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.response import success_response
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import ProfileUpdateRequest, UserResponse
from app.services import auth_service

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", summary="Lấy thông tin tài khoản hiện tại (US-11)")
def get_me(response: Response, current_user: User = Depends(get_current_user)) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    user_dto = UserResponse.model_validate(current_user)
    return success_response(
        data=user_dto.model_dump(mode="json"),
        message="Lấy thông tin tài khoản thành công.",
    )


@router.patch("/me", summary="Cập nhật hồ sơ cá nhân (US-11)")
def patch_me(
    payload: ProfileUpdateRequest,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    updated = auth_service.update_profile(db, current_user, payload)
    return success_response(
        data=updated.model_dump(mode="json"),
        message="Cập nhật hồ sơ thành công.",
    )
