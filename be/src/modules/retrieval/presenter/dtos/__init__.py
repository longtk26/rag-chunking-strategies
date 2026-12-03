from pydantic import BaseModel


class RetrieverResponseDto(BaseModel):
    name: str
    title: str
    summary: str


__all__ = ["RetrieverResponseDto"]
