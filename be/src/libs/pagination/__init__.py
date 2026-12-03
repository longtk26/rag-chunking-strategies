from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PageQueryDto(BaseModel):
    offset: int = Field(0, ge=0)
    limit: int = Field(50, ge=1, le=500)


class PageDto(BaseModel, Generic[T]):
    items: list[T]
    total: int
    offset: int
    limit: int


__all__ = ["PageDto", "PageQueryDto"]
