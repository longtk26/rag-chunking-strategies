import time
from typing import Annotated

from fastapi import Depends

from src.configs import get_logger
from src.libs.exceptions import BadRequestException, ErrorCode, NotFoundException
from src.modules.chunking.infrastructure.strategies import ChunkingStrategyFactoryDep
from src.modules.chunking.infrastructure.validation import covered_chars, validate_chunks
from src.modules.chunking.presenter.dtos import (
    ChunkDto,
    ChunkStatsDto,
    PreviewChunksRequestDto,
    PreviewChunksResponseDto,
)
from src.modules.datasets.infrastructure.persistence import IDatasetRepoDep
from src.modules.shared.domain.entities import DocumentEntity

log = get_logger(__name__)


class PreviewChunksUsecase:
    """Chunk one document with one strategy and report what came out: the
    playground in the UI, and the quickest way to debug your strategy."""

    def __init__(self, factory: ChunkingStrategyFactoryDep, dataset_repo: IDatasetRepoDep):
        self.factory = factory
        self.dataset_repo = dataset_repo

    async def execute(self, req: PreviewChunksRequestDto) -> PreviewChunksResponseDto:
        strategy = self.factory.create(req.strategy, req.params)
        doc = self._document(req)
        t0 = time.perf_counter()
        try:
            chunks = strategy.chunk(doc)
        except NotImplementedError as e:
            raise BadRequestException(str(e), ErrorCode.STRATEGY_NOT_IMPLEMENTED) from e
        elapsed = (time.perf_counter() - t0) * 1000
        problems = validate_chunks(strategy, doc, chunks)
        lengths = [len(c.text) for c in chunks] or [0]
        nonspace = sum(1 for ch in doc.text if not ch.isspace()) or 1
        covered = sum(
            sum(1 for ch in doc.text[s:e] if not ch.isspace())
            for s, e in covered_chars([(c.start, min(c.end, len(doc.text))) for c in chunks])
        )
        log.info(
            "preview", extra={"strategy": req.strategy, "doc": doc.id, "chunks": len(chunks), "problems": len(problems)}
        )
        return PreviewChunksResponseDto(
            strategy=req.strategy,
            params=strategy.params.model_dump(),
            doc_id=doc.id,
            title=doc.title,
            text=doc.text,
            problems=problems,
            elapsed_ms=round(elapsed, 2),
            chunks=[
                ChunkDto(
                    index=c.index,
                    start=c.start,
                    end=c.end,
                    context_start=c.returned_span[0],
                    context_end=c.returned_span[1],
                    text=c.text,
                    meta=c.meta,
                )
                for c in chunks
            ],
            stats=ChunkStatsDto(
                count=len(chunks),
                mean_chars=round(sum(lengths) / len(lengths), 1),
                min_chars=min(lengths),
                max_chars=max(lengths),
                coverage=round(covered / nonspace, 4),
            ),
        )

    def _document(self, req: PreviewChunksRequestDto) -> DocumentEntity:
        if req.text is not None:
            return DocumentEntity(id="pasted", title=req.title or "Pasted text", text=req.text)
        if self.dataset_repo.get(req.dataset) is None:
            raise NotFoundException(f"Dataset '{req.dataset}' not found", ErrorCode.DATASET_NOT_FOUND)
        doc = self.dataset_repo.documents(req.dataset).get(req.doc_id)
        if doc is None:
            raise NotFoundException(f"Document '{req.doc_id}' not found", ErrorCode.DOCUMENT_NOT_FOUND)
        return doc


PreviewChunksUsecaseDep = Annotated[PreviewChunksUsecase, Depends(PreviewChunksUsecase)]
