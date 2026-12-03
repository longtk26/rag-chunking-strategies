from typing import Annotated

from fastapi import Depends

from src.libs.exceptions import ErrorCode, NotFoundException
from src.modules.retrieval.ports.output import IRetriever

from .bm25 import BM25Retriever
from .dense import DenseRetriever
from .random_retriever import RandomRetriever

RETRIEVERS: dict[str, type[IRetriever]] = {
    BM25Retriever.name: BM25Retriever,
    DenseRetriever.name: DenseRetriever,
    RandomRetriever.name: RandomRetriever,
}


class RetrieverFactory:
    def classes(self) -> dict[str, type[IRetriever]]:
        return dict(RETRIEVERS)

    def create(self, name: str, seed: int = 13) -> IRetriever:
        if name == BM25Retriever.name:
            return BM25Retriever()
        if name == RandomRetriever.name:
            return RandomRetriever(seed)
        if name == DenseRetriever.name:
            from src.modules.shared.infrastructure.adapters.fastembed_embedder import get_embedder

            return DenseRetriever(get_embedder())
        raise NotFoundException(
            f"Unknown retriever '{name}'", ErrorCode.RETRIEVER_NOT_FOUND, {"available": sorted(RETRIEVERS)}
        )


RetrieverFactoryDep = Annotated[RetrieverFactory, Depends(RetrieverFactory)]
