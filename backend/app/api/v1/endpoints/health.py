from fastapi import APIRouter

from app.core.config import settings
from app.core.exceptions import AppError
from app.core.response import success_response
from app.services.health import database_ready

router = APIRouter()


@router.get("/health", summary="Kiểm tra trạng thái hệ thống (NFR-07)")
def health_check() -> dict:
    if not database_ready():
        raise AppError(
            code="SERVICE_UNAVAILABLE", message="Dịch vụ chưa sẵn sàng.", status_code=503
        )
    return success_response(
        data={
            "service": settings.PROJECT_NAME,
            "version": settings.VERSION,
            "environment": settings.ENVIRONMENT,
            "status": "healthy",
        },
        message="DevConnect API đang hoạt động bình thường.",
    )
