from typing import Annotated

from fastapi import Depends

from src.modules.chunking.infrastructure.strategies import ChunkingStrategyFactoryDep, is_implemented
from src.modules.chunking.presenter.dtos import StrategyResponseDto


class ListStrategiesUsecase:
    def __init__(self, factory: ChunkingStrategyFactoryDep):
        self.factory = factory

    async def execute(self) -> list[StrategyResponseDto]:
        out = []
        for name, cls in sorted(self.factory.classes().items(), key=lambda kv: (kv[1].target_dataset or "00", kv[0])):
            out.append(
                StrategyResponseDto(
                    name=name,
                    title=cls.title,
                    summary=cls.summary,
                    target_dataset=cls.target_dataset,
                    implemented=is_implemented(name),
                    rewrites_text=cls.rewrites_text,
                    params_schema=cls.Params.model_json_schema(),
                    defaults=cls.Params().model_dump(),
                )
            )
        return out


ListStrategiesUsecaseDep = Annotated[ListStrategiesUsecase, Depends(ListStrategiesUsecase)]
