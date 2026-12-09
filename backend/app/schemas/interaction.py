from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, field_validator

from app.schemas.article import ArticleSummary
from app.schemas.auth import AuthorSummary


class CommentCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(..., min_length=1, max_length=2000)
    parent_id: StrictInt | None = Field(default=None, ge=1)

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Nội dung bình luận không được để trống.")
        if len(trimmed) > 2000:
            raise ValueError("Nội dung bình luận tối đa 2.000 ký tự.")
        return trimmed


class CommentResponse(BaseModel):
    id: int
    article_id: int
    parent_id: int | None = None
    content: str
    is_deleted: bool
    author: AuthorSummary | None = None
    created_at: datetime
    updated_at: datetime
    replies: list["CommentResponse"] = Field(default_factory=list)


class CommentDeleteResult(BaseModel):
    id: int
    is_deleted: bool


class VoteWriteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: StrictInt

    @field_validator("value")
    @classmethod
    def check_vote_value(cls, value: int) -> int:
        if value not in (-1, 0, 1):
            raise ValueError("Giá trị vote phải là -1, 0 hoặc 1.")
        return value


class VoteResult(BaseModel):
    article_id: int
    user_vote: Literal[-1, 0, 1]
    vote_score: int


class BookmarkWriteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    saved: StrictBool


class BookmarkResult(BaseModel):
    article_id: int
    saved: bool


class BookmarkListItem(BaseModel):
    id: int
    article_id: int
    created_at: datetime
    article: ArticleSummary | None = None
