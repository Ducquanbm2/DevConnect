from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ModerationWriteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["hide", "unhide", "delete"]
    reason: str = Field(..., min_length=1, max_length=500)
    expected_updated_at: datetime
    confirm_delete: bool = False

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Lý do kiểm duyệt không được để trống.")
        return trimmed


class ModerationResult(BaseModel):
    id: int
    status: Literal["DRAFT", "PUBLISHED"]
    is_hidden: bool
    deleted_at: datetime | None = None
    updated_at: datetime
