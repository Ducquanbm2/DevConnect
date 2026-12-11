from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    TokenData,
    UserResponse,
)


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_active_user_by_id(db: Session, user_id: int) -> User | None:
    user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if user is None or not user.is_active:
        return None
    return user


def register_user(db: Session, payload: RegisterRequest) -> UserResponse:
    email_norm = normalize_email(str(payload.email))
    existing_email = db.execute(
        select(User).where(func.lower(User.email) == email_norm)
    ).scalar_one_or_none()
    if existing_email is not None:
        raise ConflictError(code="EMAIL_EXISTS", message="Email đã được sử dụng.")

    existing_username = db.execute(
        select(User).where(User.username == payload.username)
    ).scalar_one_or_none()
    if existing_username is not None:
        raise ConflictError(code="USERNAME_EXISTS", message="Tên đăng nhập đã được sử dụng.")

    user = User(
        email=email_norm,
        username=payload.username,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        role="USER",  # BR-01: registration always assigns USER
        is_active=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            code="ACCOUNT_CONFLICT", message="Email hoặc tên đăng nhập đã tồn tại."
        ) from exc
    db.refresh(user)
    return UserResponse.model_validate(user)


def authenticate_user(db: Session, payload: LoginRequest) -> TokenData:
    email_norm = normalize_email(str(payload.email))
    user = db.execute(
        select(User).where(func.lower(User.email) == email_norm)
    ).scalar_one_or_none()

    if user is None or not verify_password(payload.password, user.password_hash):
        raise UnauthorizedError(
            code="INVALID_CREDENTIALS",
            message="Email hoặc mật khẩu không đúng.",
        )

    if not user.is_active:
        raise UnauthorizedError(
            code="INVALID_CREDENTIALS",
            message="Email hoặc mật khẩu không đúng.",
        )

    token = create_access_token(subject=user.id, role=user.role)
    return TokenData(
        access_token=token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


def update_profile(db: Session, user: User, payload: ProfileUpdateRequest) -> UserResponse:
    fields = payload.model_fields_set
    if "full_name" in fields:
        user.full_name = payload.full_name
    if "bio" in fields:
        user.bio = payload.bio
    if "avatar_url" in fields:
        user.avatar_url = payload.avatar_url
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)
