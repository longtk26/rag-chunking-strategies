import traceback
from typing import Annotated

from fastapi import Depends

from src.configs import get_logger
from src.libs.database import db_manager
from src.libs.decorators.transactional_decorator import Transactional
from src.libs.exceptions import BaseException, ErrorCode, NotFoundException
from src.modules.chunking.infrastructure.strategies import ChunkingStrategyFactory, ChunkingStrategyFactoryDep
from src.modules.datasets.infrastructure.persistence import IDatasetRepoDep, JsonlDatasetRepository
from src.modules.evaluation.infrastructure.persistence import EvalRunRepository, IEvalRunRepoDep
from src.modules.evaluation.usecases.evaluator import Evaluator
from src.modules.retrieval.infrastructure.retrievers import RetrieverFactory, RetrieverFactoryDep
from src.modules.shared.domain.entities import EvalRunStatus

log = get_logger(__name__)


class RunEvaluationUsecase:
    """Executes a pending run: loads the dataset, runs the Evaluator, stores
    the per-question results and the aggregate metrics. Each state change is
    its own transaction, so progress is visible while the run goes."""

    def __init__(
        self,
        run_repo: IEvalRunRepoDep,
        dataset_repo: IDatasetRepoDep,
        strategy_factory: ChunkingStrategyFactoryDep,
        retriever_factory: RetrieverFactoryDep,
    ):
        self.run_repo = run_repo
        self.dataset_repo = dataset_repo
        self.strategy_factory = strategy_factory
        self.retriever_factory = retriever_factory

    def execute(self, run_id: int) -> None:
        run = self.run_repo.get(run_id)
        if run is None:
            raise NotFoundException(f"Eval run {run_id} not found", ErrorCode.EVAL_RUN_NOT_FOUND)
        cfg = run.config
        self._set(run_id, status=EvalRunStatus.RUNNING, progress=0.0)
        try:
            dataset = self.dataset_repo.get(cfg.dataset)
            if dataset is None:
                raise NotFoundException(f"Dataset '{cfg.dataset}' not found", ErrorCode.DATASET_NOT_FOUND)
            evaluator = Evaluator(
                self.strategy_factory.create(cfg.strategy, cfg.strategy_params),
                self.retriever_factory.create(cfg.retriever, cfg.seed),
            )
            last = [0.0]

            def progress(p: float):
                if p - last[0] >= 0.05 or p >= 1.0:
                    last[0] = p
                    self._set(run_id, progress=round(min(p, 0.99), 3))

            metrics, results = evaluator.run(
                cfg,
                dataset,
                self.dataset_repo.documents(cfg.dataset),
                self.dataset_repo.questions(cfg.dataset),
                progress,
            )
            self._finish(run_id, metrics, results)
        except BaseException as e:
            log.warning("eval run failed", extra={"run_id": run_id, "error": e.detail})
            details = f"\n{e.details}" if e.details else ""
            self._set(run_id, status=EvalRunStatus.FAILED, error=f"{e.detail}{details}", finished=True)
        except Exception as e:  # noqa: BLE001 - a run must end as failed, never stay "running"
            log.exception("eval run crashed", extra={"run_id": run_id})
            self._set(
                run_id,
                status=EvalRunStatus.FAILED,
                error=f"{type(e).__name__}: {e}\n" + "".join(traceback.format_exc(limit=5)),
                finished=True,
            )

    @Transactional
    def _set(self, run_id: int, **fields) -> None:
        self.run_repo.update(run_id, **fields)

    @Transactional
    def _finish(self, run_id: int, metrics: dict, results) -> None:
        self.run_repo.add_results(run_id, results)
        self.run_repo.update(run_id, status=EvalRunStatus.COMPLETED, progress=1.0, metrics=metrics, finished=True)


RunEvaluationUsecaseDep = Annotated[RunEvaluationUsecase, Depends(RunEvaluationUsecase)]


def run_evaluation_in_new_session(run_id: int) -> None:
    """Entry point for background tasks and the CLI: request-scoped
    dependencies are gone by then, so wire the use case by hand with a fresh
    session (same classes the DI container would use)."""
    with db_manager.new_session() as session:
        RunEvaluationUsecase(
            EvalRunRepository(session), JsonlDatasetRepository(), ChunkingStrategyFactory(), RetrieverFactory()
        ).execute(run_id)
