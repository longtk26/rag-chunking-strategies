from typing import Any

from pydantic import BaseModel, Field, model_validator


class ChunkEntity(BaseModel):
    """One chunk produced by a chunking strategy.

    Three spans/texts, because strategies differ in what they search and what
    they give the LLM:

      start, end                 the span of the document this chunk was cut from
      text                       what gets indexed (embedded / BM25). Usually
                                 doc.text[start:end]; differs for contextual
                                 chunks (a header is prepended) and propositions
                                 (rewritten text).
      context_start, context_end the span handed to the LLM when this chunk is
                                 retrieved. None means "same as start/end".
                                 Parent-child and sentence-window set it to the
                                 parent / window around the small chunk.

    The evaluation scores the context span: that is what the LLM would read.
    """

    doc_id: str
    index: int  # position of the chunk inside its document
    start: int
    end: int
    text: str
    context_start: int | None = None
    context_end: int | None = None
    meta: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check_spans(self):
        if not 0 <= self.start < self.end:
            raise ValueError(f"chunk span [{self.start}, {self.end}) is empty or negative")
        if (self.context_start is None) != (self.context_end is None):
            raise ValueError("set both context_start and context_end, or neither")
        if self.context_start is not None and not (self.context_start <= self.start and self.end <= self.context_end):
            raise ValueError("the context span must contain the chunk span")
        return self

    @property
    def returned_span(self) -> tuple[int, int]:
        if self.context_start is None:
            return self.start, self.end
        return self.context_start, self.context_end
