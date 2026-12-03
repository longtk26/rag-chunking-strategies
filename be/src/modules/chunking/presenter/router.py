from fastapi import APIRouter, Request

from src.configs import config
from src.libs.rate_limit import limiter
from src.modules.chunking.presenter.dtos import (
    PreviewChunksRequestDto,
    PreviewChunksResponseDto,
    StrategyResponseDto,
)
from src.modules.chunking.usecases import ListStrategiesUsecaseDep, PreviewChunksUsecaseDep

chunking_router = APIRouter(prefix="/chunking", tags=["chunking"])


@chunking_router.get("/strategies", response_model=list[StrategyResponseDto])
async def list_strategies(usecase: ListStrategiesUsecaseDep):
    return await usecase.execute()


@chunking_router.post("/preview", response_model=PreviewChunksResponseDto)
@limiter.limit(config.rate_limit_heavy)
async def preview_chunks(request: Request, body: PreviewChunksRequestDto, usecase: PreviewChunksUsecaseDep):
    return await usecase.execute(body)
