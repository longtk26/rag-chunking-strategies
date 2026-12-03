from fastapi import APIRouter

from src.modules.retrieval.presenter.dtos import RetrieverResponseDto
from src.modules.retrieval.usecases import ListRetrieversUsecaseDep

retrieval_router = APIRouter(prefix="/retrieval", tags=["retrieval"])


@retrieval_router.get("/retrievers", response_model=list[RetrieverResponseDto])
async def list_retrievers(usecase: ListRetrieversUsecaseDep):
    return await usecase.execute()


__all__ = ["retrieval_router"]
