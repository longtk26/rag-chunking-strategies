from typing import Any

from pydantic import BaseModel, Field, model_validator


class StrategyResponseDto(BaseModel):
    name: str
    title: str
    summary: str
    target_dataset: str
    implemented: bool
    rewrites_text: bool
    params_schema: dict[str, Any]  # JSON schema: the UI renders the settings form from it
    defaults: dict[str, Any]


class PreviewChunksRequestDto(BaseModel):
    strategy: str = Field(min_length=1, max_length=50)
    params: dict[str, Any] = Field(default_factory=dict)
    # either a dataset document, or pasted text
    dataset: str | None = Field(None, pattern=r"^(toy|large)/[0-9]{2}_[a-z_]+$")
    doc_id: str | None = Field(None, max_length=500)
    text: str | None = Field(None, max_length=500_000)
    title: str = Field("", max_length=300)

    @model_validator(mode="after")
    def _one_source(self):
        has_doc = bool(self.dataset and self.doc_id)
        if has_doc == (self.text is not None):
            raise ValueError("send either dataset + doc_id, or text")
        return self


class ChunkDto(BaseModel):
    index: int
    start: int
    end: int
    context_start: int
    context_end: int
    text: str
    meta: dict[str, Any]


class ChunkStatsDto(BaseModel):
    count: int
    mean_chars: float
    min_chars: int
    max_chars: int
    coverage: float  # share of non-space characters inside some chunk span


class PreviewChunksResponseDto(BaseModel):
    strategy: str
    params: dict[str, Any]  # the validated params, defaults filled in
    doc_id: str
    title: str
    text: str
    chunks: list[ChunkDto]
    stats: ChunkStatsDto
    problems: list[str]  # contract violations; [] = valid
    elapsed_ms: float
