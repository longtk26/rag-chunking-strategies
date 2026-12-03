from typing import Annotated

from fastapi import Depends

from src.modules.retrieval.infrastructure.retrievers import RetrieverFactoryDep
from src.modules.retrieval.presenter.dtos import RetrieverResponseDto


class ListRetrieversUsecase:
    def __init__(self, factory: RetrieverFactoryDep):
        self.factory = factory

    async def execute(self) -> list[RetrieverResponseDto]:
        return [
            RetrieverResponseDto(name=c.name, title=c.title, summary=c.summary) for c in self.factory.classes().values()
        ]


ListRetrieversUsecaseDep = Annotated[ListRetrieversUsecase, Depends(ListRetrieversUsecase)]

__all__ = ["ListRetrieversUsecaseDep"]
