import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


class TagWriteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=64)
    description: str | None = Field(default=None, max_length=255)
    color_hex: str = Field(default="#3B82F6")

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Tên Tag không được để trống.")
        if len(trimmed) > 64:
            raise ValueError("Tên Tag tối đa 64 ký tự.")
        return trimmed

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        trimmed = value.strip()
        return trimmed or None

    @field_validator("color_hex")
    @classmethod
    def validate_color_hex(cls, value: str) -> str:
        trimmed = value.strip()
        if not HEX_COLOR_RE.fullmatch(trimmed):
            raise ValueError("Màu hiển thị phải đúng định dạng #RRGGBB.")
        return trimmed.upper()


class TagResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    normalized_name: str
    slug: str
    description: str | None = None
    color_hex: str
    created_at: datetime
