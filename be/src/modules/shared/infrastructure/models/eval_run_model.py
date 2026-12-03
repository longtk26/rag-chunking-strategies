import datetime as dt
from typing import Any

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, func
from sqlmodel import Field, SQLModel


class EvalRunModel(SQLModel, table=True):
    __tablename__ = "eval_runs"

    id: int | None = Field(default=None, primary_key=True)
    dataset: str = Field(index=True)
    strategy: str = Field(index=True)
    strategy_params: dict[str, Any] = Field(default_factory=dict, sa_type=JSON)
    retriever: str
    k: int
    max_questions: int | None = None
    seed: int = 13
    label: str = ""
    status: str = Field(default="pending", index=True)
    progress: float = 0.0
    error: str | None = None
    metrics: dict[str, Any] = Field(default_factory=dict, sa_type=JSON)
    created_at: dt.datetime | None = Field(
        default=None, sa_column=Column(DateTime(timezone=True), server_default=func.now())
    )
    finished_at: dt.datetime | None = Field(default=None, sa_type=DateTime(timezone=True))


class QuestionResultModel(SQLModel, table=True):
    __tablename__ = "eval_question_results"

    id: int | None = Field(default=None, primary_key=True)
    run_id: int = Field(
        sa_column=Column(Integer, ForeignKey("eval_runs.id", ondelete="CASCADE"), index=True, nullable=False)
    )
    question_id: str = Field(index=True)
    question: str
    answer: str
    type: str = Field(index=True)
    recall: float | None = None
    precision: float | None = None
    iou: float | None = None
    hit: bool | None = None
    complete: bool | None = None
    reciprocal_rank: float | None = None
    retrieved_chars: int = 0
    evidence: list[dict[str, Any]] = Field(default_factory=list, sa_type=JSON)
    retrieved: list[dict[str, Any]] = Field(default_factory=list, sa_type=JSON)
