import jwt
from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User
from app.services import auth_service


def _extract_bearer_token(authorization: str | None) -> str | None:
    if authorization is None:
        return None
    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise UnauthorizedError(code="UNAUTHORIZED", message="Token xác thực không hợp lệ.")
    return parts[1].strip()


def _resolve_user_from_token(db: Session, token: str) -> User:
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, ValueError, KeyError) as exc:
        raise UnauthorizedError(
            code="UNAUTHORIZED",
            message="Phiên đăng nhập không hợp lệ hoặc đã hết hạn.",
        ) from exc

    user = auth_service.get_active_user_by_id(db, user_id)
    if user is None:
        raise UnauthorizedError(
            code="UNAUTHORIZED",
            message="Tài khoản không tồn tại hoặc đã bị vô hiệu hóa.",
        )
    return user


def get_optional_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User | None:
    """Return authenticated user if Bearer token is sent; invalid token raises 401."""
    token = _extract_bearer_token(authorization)
    if token is None:
        return None
    return _resolve_user_from_token(db, token)


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    """Require a valid, active authenticated user."""
    token = _extract_bearer_token(authorization)
    if token is None:
        raise UnauthorizedError(code="UNAUTHORIZED", message="Vui lòng đăng nhập để tiếp tục.")
    return _resolve_user_from_token(db, token)


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Require ADMIN role (BR-01, NFR-04)."""
    if current_user.role != "ADMIN":
        raise ForbiddenError(
            code="FORBIDDEN",
            message="Bạn không có quyền quản trị để thực hiện thao tác này.",
        )
    return current_user
