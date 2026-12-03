from src.modules.chunking.ports.output import IChunkingStrategy
from src.modules.shared.domain.entities import ChunkEntity, DocumentEntity

from .registry import register


@register
class WholeDocumentStrategy(IChunkingStrategy):
    """Sanity baseline: the whole document is one chunk.

    With scope="document" every question's evidence is inside the only chunk,
    so recall@1 must be exactly 1.0. If it isn't, the evaluation is broken,
    not the chunker. Precision is tiny: that is the price of no chunking."""

    name = "whole_document"
    title = "Whole document (baseline)"
    summary = "No chunking: one chunk per document. Sanity check for the evaluator."

    def chunk(self, doc: DocumentEntity) -> list[ChunkEntity]:
        if not doc.text.strip():
            return []
        return [self.make_chunk(doc, 0, 0, len(doc.text))]
