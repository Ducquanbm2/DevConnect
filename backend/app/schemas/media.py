import uuid
from typing import Literal

from pydantic import BaseModel


class UploadImageResponse(BaseModel):
    id: uuid.UUID
    url: str
    mime_type: Literal["image/png", "image/jpeg", "image/webp"]
    size_bytes: int
    width: int
    height: int
