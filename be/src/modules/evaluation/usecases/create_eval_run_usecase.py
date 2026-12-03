from typing import Annotated

from fastapi import Depends

from src.configs import get_logger
from src.libs.decorators.transactional_decorator import Transactional
from src.libs.exceptions import BadRequestException, ErrorCode, NotFoundException
from src.modules.chunking.infrastructure.strategies import ChunkingStrategyFactoryDep, is_implemented
from src.modules.datasets.infrastructure.persistence import IDatasetRepoDep
from src.modules.evaluation.infrastructure.persistence import IEvalRunRepoDep
from src.modules.evaluation.presenter.dtos import CreateEvalRunRequestDto, EvalRunResponseDto
from src.modules.retrieval.infrastructure.retrievers import RETRIEVERS
from src.modules.shared.domain.entities import EvalRunEntity

log = get_logger(__name__)


class CreateEvalRunUsecase:
    """Validate the config and store a pending run (the caller starts it)."""

    def __init__(
        self, run_repo: IEvalRunRepoDep, dataset_repo: IDatasetRepoDep, strategy_factory: ChunkingStrategyFactoryDep
    ):
        self.run_repo = run_repo
        self.dataset_repo = dataset_repo
        self.strategy_factory = strategy_factory

    @Transactional
    async def execute(self, dto: CreateEvalRunRequestDto) -> EvalRunResponseDto:
        cfg = dto.to_entity()
        if self.dataset_repo.get(cfg.dataset) is None:
            raise NotFoundException(f"Dataset '{cfg.dataset}' not found", ErrorCode.DATASET_NOT_FOUND)
        strategy = self.strategy_factory.create(cfg.strategy, cfg.strategy_params)  # 404/400 on bad input
        if not is_implemented(cfg.strategy):
            raise BadRequestException(
                f"Strategy '{cfg.strategy}' is not implemented yet", ErrorCode.STRATEGY_NOT_IMPLEMENTED
            )
        if cfg.retriever not in RETRIEVERS:
            raise NotFoundException(
                f"Unknown retriever '{cfg.retriever}'", ErrorCode.RETRIEVER_NOT_FOUND, {"available": sorted(RETRIEVERS)}
            )
        cfg.strategy_params = strategy.params.model_dump()  # store with defaults filled in
        run = self.run_repo.create(EvalRunEntity(config=cfg))
        log.info("eval run created", extra={"run_id": run.id, "dataset": cfg.dataset, "strategy": cfg.strategy})
        return EvalRunResponseDto.from_entity(run)


CreateEvalRunUsecaseDep = Annotated[CreateEvalRunUsecase, Depends(CreateEvalRunUsecase)]
