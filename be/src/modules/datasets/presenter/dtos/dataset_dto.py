from typing import Any

from pydantic import BaseModel

from src.modules.shared.domain.entities import DatasetEntity, DocumentEntity, QuestionEntity


class DatasetResponseDto(BaseModel):
    key: str
    name: str
    tier: str
    strategy: str
    source: str
    license: str
    url: str
    scope: str
    docs: int
    chars: int
    questions: int
    question_types: dict[str, int]
    notes: str

    @classmethod
    def from_entity(cls, e: DatasetEntity) -> "DatasetResponseDto":
        return cls(key=e.key, **e.model_dump())


class DocumentSummaryDto(BaseModel):
    id: str
    title: str
    chars: int


class DocumentResponseDto(BaseModel):
    id: str
    title: str
    text: str
    meta: dict[str, Any]

    @classmethod
    def from_entity(cls, e: DocumentEntity) -> "DocumentResponseDto":
        return cls(**e.model_dump())


class EvidenceDto(BaseModel):
    doc: str
    start: int
    end: int
    text: str


class QuestionResponseDto(BaseModel):
    id: str
    question: str
    answer: str
    type: str
    evidence: list[EvidenceDto]
    meta: dict[str, Any]

    @classmethod
    def from_entity(cls, q: QuestionEntity) -> "QuestionResponseDto":
        return cls(
            id=q.id,
            question=q.question,
            answer=q.answer,
            type=q.type,
            meta=q.meta,
            evidence=[EvidenceDto(doc=e.doc, start=e.start, end=e.end, text=e.text) for e in q.evidence],
        )
