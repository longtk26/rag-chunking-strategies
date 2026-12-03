import datetime as dt
from typing import Any

from pydantic import BaseModel, Field

from src.modules.shared.domain.entities import EvalConfigEntity, EvalRunEntity, QuestionResultEntity


class CreateEvalRunRequestDto(BaseModel):
    dataset: str = Field(pattern=r"^(toy|large)/[0-9]{2}_[a-z_]+$", examples=["large/01_fixed_size"])
    strategy: str = Field(min_length=1, max_length=50, examples=["fixed_size"])
    strategy_params: dict[str, Any] = Field(default_factory=dict, examples=[{"size": 500, "overlap": 50}])
    retriever: str = Field("bm25", max_length=20)
    k: int = Field(5, ge=1, le=50)
    max_questions: int | None = Field(300, ge=1, le=100_000, description="null = every question")
    seed: int = 13
    label: str = Field("", max_length=200)

    def to_entity(self) -> EvalConfigEntity:
        return EvalConfigEntity(**self.model_dump())


class EvalRunResponseDto(BaseModel):
    id: int
    dataset: str
    strategy: str
    strategy_params: dict[str, Any]
    retriever: str
    k: int
    max_questions: int | None
    seed: int
    label: str
    status: str
    progress: float
    error: str | None
    metrics: dict[str, Any]
    created_at: dt.datetime | None
    finished_at: dt.datetime | None

    @classmethod
    def from_entity(cls, e: EvalRunEntity) -> "EvalRunResponseDto":
        return cls(
            id=e.id,
            **e.config.model_dump(),
            status=str(e.status),
            progress=e.progress,
            error=e.error,
            metrics=e.metrics,
            created_at=e.created_at,
            finished_at=e.finished_at,
        )


class RetrievedChunkDto(BaseModel):
    rank: int
    score: float
    doc_id: str
    chunk_index: int
    start: int
    end: int


class EvidenceSpanDto(BaseModel):
    doc: str
    start: int
    end: int
    text: str


class QuestionResultDto(BaseModel):
    question_id: str
    question: str
    answer: str
    type: str
    recall: float | None
    precision: float | None
    iou: float | None
    hit: bool | None
    complete: bool | None
    reciprocal_rank: float | None
    retrieved_chars: int
    evidence: list[EvidenceSpanDto]
    retrieved: list[RetrievedChunkDto]

    @classmethod
    def from_entity(cls, r: QuestionResultEntity) -> "QuestionResultDto":
        return cls(
            **r.model_dump(exclude={"run_id", "evidence", "retrieved"}),
            evidence=[EvidenceSpanDto(doc=e.doc, start=e.start, end=e.end, text=e.text) for e in r.evidence],
            retrieved=[RetrievedChunkDto(**x.model_dump()) for x in r.retrieved],
        )


class DocumentTextDto(BaseModel):
    id: str
    title: str
    text: str


class QuestionDetailDto(BaseModel):
    run: EvalRunResponseDto
    result: QuestionResultDto
    documents: list[DocumentTextDto]  # every document that holds evidence or a retrieved chunk


class LeaderboardCellDto(BaseModel):
    dataset: str
    strategy: str
    run_id: int
    retriever: str
    k: int
    recall: float
    precision: float
    iou: float
    mrr: float
    complete: float
    questions: int


class CompareRunsResponseDto(BaseModel):
    runs: list[EvalRunResponseDto]
    common_questions: int
    metrics: dict[str, dict[str, Any]]  # metric -> paired bootstrap of run[1] - run[0]
    questions: list[dict[str, Any]]  # per question: id, type, question, recall per run
