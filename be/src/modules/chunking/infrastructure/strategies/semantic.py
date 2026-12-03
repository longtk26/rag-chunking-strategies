from typing import Literal

from pydantic import Field

from src.modules.chunking.ports.output import IChunkingStrategy, StrategyParams
from src.modules.shared.domain.entities import ChunkEntity, DocumentEntity

from .registry import register


class SemanticParams(StrategyParams):
    unit: Literal["sentence", "line"] = Field("sentence", description="'line' suits transcripts: one turn per line")
    buffer: int = Field(1, ge=0, le=5, description="Neighbours on each side joined before embedding, to smooth noise")
    breakpoint_percentile: float = Field(
        90, ge=50, le=99, description="Cut where the distance is above this percentile"
    )
    min_chunk_chars: int = Field(200, ge=0)
    max_chunk_chars: int = Field(3000, ge=200)


@register
class SemanticStrategy(IChunkingStrategy):
    """TODO: implement me. Guide: docs/chunking-guide.md#semantic

    LangChain: langchain_experimental SemanticChunker(as_lc_embeddings(self.deps.embedder),
    buffer_size, breakpoint_threshold_type='percentile', breakpoint_threshold_amount,
    add_start_index=True); sentence_split_regex=r'\n' for unit='line'.

    Embed every sentence (or turn) and cut where the meaning shifts: where the similarity between
    neighbours drops below a percentile threshold.
    """

    name = "semantic"
    title = "Semantic"
    summary = (
        "Embed every sentence (or turn) and cut where the meaning shifts: where the similarity "
        "between neighbours drops below a percentile threshold."
    )
    target_dataset = "05_semantic"
    Params = SemanticParams

    params: SemanticParams

    def chunk(self, doc: DocumentEntity) -> list[ChunkEntity]:
        raise NotImplementedError("semantic: not implemented yet, see docs/chunking-guide.md#semantic")
