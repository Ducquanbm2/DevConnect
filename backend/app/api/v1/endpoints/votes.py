from fastapi import APIRouter, Depends, Path, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.response import success_response
from app.db.session import get_db
from app.models.user import User
from app.schemas.interaction import VoteWriteRequest
from app.services import interaction_service

router = APIRouter(tags=["Votes"])


@router.post(
    "/articles/{article_id}/vote",
    summary="Upvote (+1), Downvote (-1) hoặc hủy vote (0) (US-04 / BR-05, BR-09)",
)
def cast_vote(
    payload: VoteWriteRequest,
    response: Response,
    article_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    data = interaction_service.cast_vote(
        db, current_user=current_user, article_id=article_id, value=payload.value
    )
    return success_response(data=data, message="Cập nhật đánh giá thành công.")
