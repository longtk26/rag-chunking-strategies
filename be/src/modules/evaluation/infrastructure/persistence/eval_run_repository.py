import datetime as dt
from typing import Annotated, Any

from fastapi import Depends
from sqlalchemy import asc, delete, desc, func, nulls_last
from sqlmodel import Session, select

from src.libs.database import SessionDep
from src.modules.evaluation.ports.output import IEvalRunRepository
from src.modules.shared.domain.entities import (
    EvalConfigEntity,
    EvalRunEntity,
    EvalRunStatus,
    EvidenceEntity,
    QuestionResultEntity,
    RetrievedChunkEntity,
)
from src.modules.shared.infrastructure.models import EvalRunModel, QuestionResultModel

SORTS = {
    "recall_asc": (asc(QuestionResultModel.recall), QuestionResultModel.id),
    "recall_desc": (desc(QuestionResultModel.recall), QuestionResultModel.id),
    "rank_asc": (desc(QuestionResultModel.reciprocal_rank), QuestionResultModel.id),
    "id": (QuestionResultModel.id,),
}


class EvalRunRepository(IEvalRunRepository):
    def __init__(self, session: SessionDep):
        self.session: Session = session

    # --- runs ---
    def create(self, run: EvalRunEntity) -> EvalRunEntity:
        model = self.__to_model(run)
        self.session.add(model)
        self.session.flush()
        self.session.refresh(model)
        return self.__to_entity(model)

    def get(self, run_id: int) -> EvalRunEntity | None:
        model = self.session.get(EvalRunModel, run_id)
        return self.__to_entity(model) if model else None

    def list_runs(self, *, dataset=None, strategy=None, status=None, offset=0, limit=50):
        q = select(EvalRunModel)
        if dataset:
            q = q.where(EvalRunModel.dataset == dataset)
        if strategy:
            q = q.where(EvalRunModel.strategy == strategy)
        if status:
            q = q.where(EvalRunModel.status == status)
        total = self.session.exec(select(func.count()).select_from(q.subquery())).one()
        rows = self.session.exec(q.order_by(desc(EvalRunModel.id)).offset(offset).limit(limit)).all()
        return [self.__to_entity(m) for m in rows], total

    def list_completed(self) -> list[EvalRunEntity]:
        rows = self.session.exec(
            select(EvalRunModel).where(EvalRunModel.status == EvalRunStatus.COMPLETED).order_by(EvalRunModel.id)
        ).all()
        return [self.__to_entity(m) for m in rows]

    def update(self, run_id: int, *, status=None, progress=None, error=None, metrics=None, finished=False):
        model = self.session.get(EvalRunModel, run_id)
        if model is None:
            return
        if status is not None:
            model.status = str(status)
        if progress is not None:
            model.progress = progress
        if error is not None:
            model.error = error
        if metrics is not None:
            model.metrics = metrics
        if finished:
            model.finished_at = dt.datetime.now(dt.UTC)
        self.session.add(model)
        self.session.flush()

    def delete(self, run_id: int) -> bool:
        model = self.session.get(EvalRunModel, run_id)
        if model is None:
            return False
        self.session.exec(delete(QuestionResultModel).where(QuestionResultModel.run_id == run_id))
        self.session.delete(model)
        self.session.flush()
        return True

    # --- per-question results ---
    def add_results(self, run_id: int, results: list[QuestionResultEntity]) -> None:
        self.session.add_all(self.__to_result_model(run_id, r) for r in results)
        self.session.flush()

    def list_results(self, run_id, *, qtype=None, outcome=None, sort="recall_asc", offset=0, limit=50):
        q = select(QuestionResultModel).where(QuestionResultModel.run_id == run_id)
        if qtype:
            q = q.where(QuestionResultModel.type == qtype)
        if outcome == "miss":
            q = q.where(QuestionResultModel.hit.is_(False))
        elif outcome == "hit":
            q = q.where(QuestionResultModel.hit.is_(True))
        elif outcome == "partial":
            q = q.where(QuestionResultModel.hit.is_(True), QuestionResultModel.complete.is_(False))
        elif outcome == "complete":
            q = q.where(QuestionResultModel.complete.is_(True))
        elif outcome == "unanswerable":
            q = q.where(QuestionResultModel.recall.is_(None))
        total = self.session.exec(select(func.count()).select_from(q.subquery())).one()
        order = [nulls_last(o) if i == 0 and sort != "id" else o for i, o in enumerate(SORTS.get(sort, SORTS["id"]))]
        rows = self.session.exec(q.order_by(*order).offset(offset).limit(limit)).all()
        return [self.__to_result_entity(m) for m in rows], total

    def get_result(self, run_id: int, question_id: str) -> QuestionResultEntity | None:
        m = self.session.exec(
            select(QuestionResultModel).where(
                QuestionResultModel.run_id == run_id, QuestionResultModel.question_id == question_id
            )
        ).first()
        return self.__to_result_entity(m) if m else None

    def results_for(self, run_id: int) -> list[QuestionResultEntity]:
        rows = self.session.exec(
            select(QuestionResultModel).where(QuestionResultModel.run_id == run_id).order_by(QuestionResultModel.id)
        ).all()
        return [self.__to_result_entity(m) for m in rows]

    # --- mapping ---
    def __to_model(self, e: EvalRunEntity) -> EvalRunModel:
        c = e.config
        return EvalRunModel(
            id=e.id,
            dataset=c.dataset,
            strategy=c.strategy,
            strategy_params=c.strategy_params,
            retriever=c.retriever,
            k=c.k,
            max_questions=c.max_questions,
            seed=c.seed,
            label=c.label,
            status=str(e.status),
            progress=e.progress,
            error=e.error,
            metrics=e.metrics,
        )

    def __to_entity(self, m: EvalRunModel) -> EvalRunEntity:
        return EvalRunEntity(
            id=m.id,
            config=EvalConfigEntity(
                dataset=m.dataset,
                strategy=m.strategy,
                strategy_params=m.strategy_params or {},
                retriever=m.retriever,
                k=m.k,
                max_questions=m.max_questions,
                seed=m.seed,
                label=m.label or "",
            ),
            status=EvalRunStatus(m.status),
            progress=m.progress,
            error=m.error,
            metrics=m.metrics or {},
            created_at=m.created_at,
            finished_at=m.finished_at,
        )

    def __to_result_model(self, run_id: int, r: QuestionResultEntity) -> QuestionResultModel:
        data: dict[str, Any] = r.model_dump(exclude={"run_id", "evidence", "retrieved"})
        return QuestionResultModel(
            run_id=run_id,
            **data,
            evidence=[e.model_dump() for e in r.evidence],
            retrieved=[x.model_dump() for x in r.retrieved],
        )

    def __to_result_entity(self, m: QuestionResultModel) -> QuestionResultEntity:
        return QuestionResultEntity(
            run_id=m.run_id,
            question_id=m.question_id,
            question=m.question,
            answer=m.answer,
            type=m.type,
            recall=m.recall,
            precision=m.precision,
            iou=m.iou,
            hit=m.hit,
            complete=m.complete,
            reciprocal_rank=m.reciprocal_rank,
            retrieved_chars=m.retrieved_chars,
            evidence=[EvidenceEntity(**e) for e in m.evidence or []],
            retrieved=[RetrievedChunkEntity(**x) for x in m.retrieved or []],
        )


IEvalRunRepoDep = Annotated[IEvalRunRepository, Depends(EvalRunRepository)]
