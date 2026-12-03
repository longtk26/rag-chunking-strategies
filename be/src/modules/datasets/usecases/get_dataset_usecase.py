from typing import Annotated

from fastapi import Depends

from src.libs.exceptions import ErrorCode, NotFoundException
from src.libs.pagination import PageDto
from src.modules.datasets.infrastructure.persistence import IDatasetRepoDep
from src.modules.datasets.presenter.dtos import (
    DatasetResponseDto,
    DocumentResponseDto,
    DocumentSummaryDto,
    QuestionResponseDto,
)


class GetDatasetUsecase:
    """Read one dataset: its meta, a page of documents, one document, a page of questions."""

    def __init__(self, dataset_repo: IDatasetRepoDep):
        self.dataset_repo = dataset_repo

    def _require(self, key: str):
        ds = self.dataset_repo.get(key)
        if ds is None:
            raise NotFoundException(f"Dataset '{key}' not found", ErrorCode.DATASET_NOT_FOUND)
        return ds

    async def meta(self, key: str) -> DatasetResponseDto:
        return DatasetResponseDto.from_entity(self._require(key))

    async def documents(self, key: str, offset: int, limit: int, q: str = "") -> PageDto[DocumentSummaryDto]:
        self._require(key)
        docs = list(self.dataset_repo.documents(key).values())
        if q:
            ql = q.lower()
            docs = [d for d in docs if ql in d.title.lower() or ql in d.id.lower()]
        page = docs[offset : offset + limit]
        return PageDto(
            items=[DocumentSummaryDto(id=d.id, title=d.title, chars=len(d.text)) for d in page],
            total=len(docs),
            offset=offset,
            limit=limit,
        )

    async def document(self, key: str, doc_id: str) -> DocumentResponseDto:
        self._require(key)
        doc = self.dataset_repo.documents(key).get(doc_id)
        if doc is None:
            raise NotFoundException(f"Document '{doc_id}' not found in '{key}'", ErrorCode.DOCUMENT_NOT_FOUND)
        return DocumentResponseDto.from_entity(doc)

    async def questions(
        self, key: str, offset: int, limit: int, qtype: str | None = None
    ) -> PageDto[QuestionResponseDto]:
        self._require(key)
        qs = self.dataset_repo.questions(key)
        if qtype:
            qs = [q for q in qs if q.type == qtype]
        return PageDto(
            items=[QuestionResponseDto.from_entity(q) for q in qs[offset : offset + limit]],
            total=len(qs),
            offset=offset,
            limit=limit,
        )


GetDatasetUsecaseDep = Annotated[GetDatasetUsecase, Depends(GetDatasetUsecase)]
