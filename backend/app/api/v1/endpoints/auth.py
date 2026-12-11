from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.rate_limit import rate_limit_auth
from app.core.response import success_response
from app.db.session import get_db
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    summary="Đăng ký tài khoản mới (US-11 / BR-01)",
    dependencies=[Depends(rate_limit_auth("register"))],
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> dict:
    user = auth_service.register_user(db, payload)
    return success_response(
        data=user.model_dump(mode="json"),
        message="Đăng ký tài khoản thành công.",
    )


@router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    summary="Đăng nhập và nhận JWT (US-11)",
    dependencies=[Depends(rate_limit_auth("login"))],
)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> dict:
    token_data = auth_service.authenticate_user(db, payload)
    return success_response(
        data=token_data.model_dump(mode="json"),
        message="Đăng nhập thành công.",
    )
