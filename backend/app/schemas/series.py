from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator

from app.schemas.article import ArticleSummary
from app.schemas.auth import AuthorSummary


class SeriesWriteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=10_000)
    article_ids: list[StrictInt] = Field(default_factory=list, max_length=200)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Tiêu đề Series không được để trống.")
        return trimmed

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        trimmed = value.strip()
        return trimmed or None

    @field_validator("article_ids")
    @classmethod
    def validate_article_ids(cls, value: list[int]) -> list[int]:
        for aid in value:
            if aid <= 0:
                raise ValueError("Article ID phải là số nguyên dương.")
        return value


class SeriesSummary(BaseModel):
    id: int
    title: str
    slug: str
    description: str | None = None
    author: AuthorSummary
    article_count: int
    created_at: datetime
    updated_at: datetime


class SeriesNavigationItem(BaseModel):
    article_id: int
    position: int
    previous_slug: str | None = None
    next_slug: str | None = None


class SeriesPublicDetail(SeriesSummary):
    articles: list[ArticleSummary]
    navigation: list[SeriesNavigationItem]


class SeriesOwnerMember(BaseModel):
    article_id: int
    position: int
    state: Literal["PUBLISHED", "DRAFT", "HIDDEN", "DELETED"]
    article: ArticleSummary | None = None


class SeriesOwnerDetail(SeriesPublicDetail):
    article_ids: list[int]
    memberships: list[SeriesOwnerMember]
