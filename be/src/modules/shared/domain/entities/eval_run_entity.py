import datetime as dt
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from .question_entity import EvidenceEntity
from .retrieval_entity import RetrievedChunkEntity


class EvalRunStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class EvalConfigEntity(BaseModel):
    dataset: str  # "large/01_fixed_size" or "toy/01_fixed_size"
    strategy: str  # registry name, e.g. "fixed_size"
    strategy_params: dict[str, Any] = Field(default_factory=dict)
    retriever: str = "bm25"
    k: int = 5
    max_questions: int | None = 300  # None = every question
    seed: int = 13
    label: str = ""


class EvalRunEntity(BaseModel):
    id: int | None = None
    config: EvalConfigEntity
    status: EvalRunStatus = EvalRunStatus.PENDING
    progress: float = 0.0  # 0..1
    error: str | None = None
    metrics: dict[str, Any] = Field(default_factory=dict)
    created_at: dt.datetime | None = None
    finished_at: dt.datetime | None = None


class QuestionResultEntity(BaseModel):
    run_id: int | None = None
    question_id: str
    question: str
    answer: str
    type: str
    recall: float | None = None  # None for unanswerable questions
    precision: float | None = None
    iou: float | None = None
    hit: bool | None = None
    complete: bool | None = None
    reciprocal_rank: float | None = None
    retrieved_chars: int = 0
    evidence: list[EvidenceEntity] = Field(default_factory=list)
    retrieved: list[RetrievedChunkEntity] = Field(default_factory=list)
