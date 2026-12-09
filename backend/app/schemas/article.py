from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator

from app.schemas.auth import AuthorSummary, validate_safe_url
from app.schemas.tag import TagResponse


class ArticleWriteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., max_length=255)
    content_markdown: str = Field(..., max_length=100_000)
    summary: str | None = Field(default=None, max_length=500)
    cover_image_url: str | None = Field(default=None, max_length=500)
    status: Literal["DRAFT", "PUBLISHED"] = "DRAFT"
    tag_ids: list[StrictInt] = Field(default_factory=list)

    @field_validator("title")
    @classmethod
    def trim_title(cls, value: str) -> str:
        return value.strip()

    @field_validator("summary")
    @classmethod
    def trim_summary(cls, value: str | None) -> str | None:
        if value is None:
            return None
        trimmed = value.strip()
        return trimmed or None

    @field_validator("cover_image_url")
    @classmethod
    def check_cover_url(cls, value: str | None) -> str | None:
        return validate_safe_url(value, allow_media_path=True)

    @field_validator("tag_ids")
    @classmethod
    def check_tag_ids(cls, value: list[int]) -> list[int]:
        for tid in value:
            if tid <= 0:
                raise ValueError("Tag ID phải là số nguyên dương.")
        return value


class ArticleUpdateRequest(ArticleWriteRequest):
    status: Literal["DRAFT", "PUBLISHED"]


class ViewerState(BaseModel):
    user_vote: Literal[-1, 0, 1] = 0
    saved: bool = False


class ArticleSeriesNavItem(BaseModel):
    series_id: int
    series_title: str
    series_slug: str
    position: int
    previous_slug: str | None = None
    previous_title: str | None = None
    next_slug: str | None = None
    next_title: str | None = None


class ArticleSummary(BaseModel):
    id: int
    title: str
    slug: str
    summary: str | None = None
    cover_image_url: str | None = None
    author: AuthorSummary
    tags: list[TagResponse]
    status: Literal["DRAFT", "PUBLISHED"]
    is_hidden: bool
    view_count: int
    vote_score: int
    published_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class ArticleDetail(ArticleSummary):
    content_markdown: str
    content_html: str
    viewer_state: ViewerState | None = None
    deleted_at: datetime | None = None
    series_navigation: ArticleSeriesNavItem | None = None


class ArticleDeleteResult(BaseModel):
    id: int
    deleted_at: datetime
