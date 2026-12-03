from typing import Annotated

from fastapi import Depends

from src.libs.decorators.transactional_decorator import Transactional
from src.libs.exceptions import BadRequestException, ErrorCode, NotFoundException
from src.libs.pagination import PageDto
from src.modules.datasets.infrastructure.persistence import IDatasetRepoDep
from src.modules.evaluation.domain.metrics import paired_bootstrap
from src.modules.evaluation.infrastructure.persistence import IEvalRunRepoDep
from src.modules.evaluation.presenter.dtos import (
    CompareRunsResponseDto,
    DocumentTextDto,
    EvalRunResponseDto,
    LeaderboardCellDto,
    QuestionDetailDto,
    QuestionResultDto,
)
from src.modules.shared.domain.entities import EvalRunEntity, EvalRunStatus


class GetEvalRunsUsecase:
    """Everything the results UI reads: runs, per-question results, one
    question with its documents, comparisons and the leaderboard."""

    def __init__(self, run_repo: IEvalRunRepoDep, dataset_repo: IDatasetRepoDep):
        self.run_repo = run_repo
        self.dataset_repo = dataset_repo

    def _require(self, run_id: int) -> EvalRunEntity:
        run = self.run_repo.get(run_id)
        if run is None:
            raise NotFoundException(f"Eval run {run_id} not found", ErrorCode.EVAL_RUN_NOT_FOUND)
        return run

    async def list_runs(
        self, dataset: str | None, strategy: str | None, status: str | None, offset: int, limit: int
    ) -> PageDto[EvalRunResponseDto]:
        runs, total = self.run_repo.list_runs(
            dataset=dataset, strategy=strategy, status=status, offset=offset, limit=limit
        )
        return PageDto(items=[EvalRunResponseDto.from_entity(r) for r in runs], total=total, offset=offset, limit=limit)

    async def get(self, run_id: int) -> EvalRunResponseDto:
        return EvalRunResponseDto.from_entity(self._require(run_id))

    async def results(
        self, run_id: int, qtype: str | None, outcome: str | None, sort: str, offset: int, limit: int
    ) -> PageDto[QuestionResultDto]:
        self._require(run_id)
        items, total = self.run_repo.list_results(
            run_id, qtype=qtype, outcome=outcome, sort=sort, offset=offset, limit=limit
        )
        return PageDto(items=[QuestionResultDto.from_entity(r) for r in items], total=total, offset=offset, limit=limit)

    async def question(self, run_id: int, question_id: str) -> QuestionDetailDto:
        run = self._require(run_id)
        result = self.run_repo.get_result(run_id, question_id)
        if result is None:
            raise NotFoundException(f"Question '{question_id}' not in run {run_id}", ErrorCode.QUESTION_NOT_FOUND)
        docs = self.dataset_repo.documents(run.config.dataset)
        ids = list(dict.fromkeys([e.doc for e in result.evidence] + [r.doc_id for r in result.retrieved]))
        return QuestionDetailDto(
            run=EvalRunResponseDto.from_entity(run),
            result=QuestionResultDto.from_entity(result),
            documents=[DocumentTextDto(id=d, title=docs[d].title, text=docs[d].text) for d in ids if d in docs],
        )

    async def compare(self, run_ids: list[int]) -> CompareRunsResponseDto:
        if len(run_ids) != 2:
            raise BadRequestException("Compare exactly two runs: ?ids=1,2")
        runs = [self._require(i) for i in run_ids]
        if runs[0].config.dataset != runs[1].config.dataset:
            raise BadRequestException("Both runs must use the same dataset")
        res = [{r.question_id: r for r in self.run_repo.results_for(run.id) if r.recall is not None} for run in runs]
        common = [q for q in res[0] if q in res[1]]
        metrics = {}
        for name, get in (
            ("recall", lambda r: r.recall),
            ("precision", lambda r: r.precision),
            ("iou", lambda r: r.iou),
            ("mrr", lambda r: r.reciprocal_rank),
            ("complete", lambda r: float(r.complete)),
        ):
            metrics[name] = paired_bootstrap([get(res[0][q]) for q in common], [get(res[1][q]) for q in common])
        questions = [
            {
                "question_id": q,
                "type": res[0][q].type,
                "question": res[0][q].question,
                "recall": [res[0][q].recall, res[1][q].recall],
            }
            for q in common
        ]
        questions.sort(key=lambda x: x["recall"][1] - x["recall"][0])
        return CompareRunsResponseDto(
            runs=[EvalRunResponseDto.from_entity(r) for r in runs],
            common_questions=len(common),
            metrics=metrics,
            questions=questions,
        )

    async def leaderboard(self, retriever: str | None, k: int | None) -> list[LeaderboardCellDto]:
        """Best completed run (by recall) per dataset x strategy."""
        best: dict[tuple[str, str], LeaderboardCellDto] = {}
        for run in self.run_repo.list_completed():
            c = run.config
            if (retriever and c.retriever != retriever) or (k and c.k != k):
                continue
            o = run.metrics.get("overall", {})
            cell = LeaderboardCellDto(
                dataset=c.dataset,
                strategy=c.strategy,
                run_id=run.id,
                retriever=c.retriever,
                k=c.k,
                recall=o.get("recall", 0),
                precision=o.get("precision", 0),
                iou=o.get("iou", 0),
                mrr=o.get("mrr", 0),
                complete=o.get("complete", 0),
                questions=run.metrics.get("counts", {}).get("questions", 0),
            )
            key = (c.dataset, c.strategy)
            if key not in best or cell.recall > best[key].recall:
                best[key] = cell
        return sorted(best.values(), key=lambda x: (x.dataset, x.strategy))


class DeleteEvalRunUsecase:
    def __init__(self, run_repo: IEvalRunRepoDep):
        self.run_repo = run_repo

    @Transactional
    async def execute(self, run_id: int) -> None:
        run = self.run_repo.get(run_id)
        if run is None:
            raise NotFoundException(f"Eval run {run_id} not found", ErrorCode.EVAL_RUN_NOT_FOUND)
        if run.status == EvalRunStatus.RUNNING:
            raise BadRequestException("Run is still running; delete it when it has finished")
        self.run_repo.delete(run_id)


GetEvalRunsUsecaseDep = Annotated[GetEvalRunsUsecase, Depends(GetEvalRunsUsecase)]
DeleteEvalRunUsecaseDep = Annotated[DeleteEvalRunUsecase, Depends(DeleteEvalRunUsecase)]
