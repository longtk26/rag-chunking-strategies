from pydantic import Field

from src.modules.chunking.ports.output import IChunkingStrategy, StrategyParams
from src.modules.shared.domain.entities import ChunkEntity, DocumentEntity

from .registry import register


class RecursiveParams(StrategyParams):
    chunk_size: int = Field(800, ge=50, le=20000, description="Maximum chunk length in characters")
    overlap: int = Field(100, ge=0, description="Characters shared by consecutive chunks")
    separators: list[str] = Field(
        default_factory=lambda: ["\n\n", "\n", ". ", " ", ""],
        description='Tried in order; "" means split anywhere',
    )


@register
class RecursiveStrategy(IChunkingStrategy):
    """TODO: implement me. Guide: docs/chunking-guide.md#recursive

    LangChain: RecursiveCharacterTextSplitter(chunk_size, chunk_overlap, separators,
    add_start_index=True), then to_chunks(doc, splitter.create_documents([doc.text])).

    Split on the biggest separator that keeps pieces under the size limit (paragraphs, then lines,
    then sentences, then words), then merge small pieces back up to the limit.
    """

    name = "recursive"
    title = "Recursive"
    summary = (
        "Split on the biggest separator that keeps pieces under the size limit (paragraphs, then "
        "lines, then sentences, then words), then merge small pieces back up to the limit."
    )
    target_dataset = "02_recursive"
    Params = RecursiveParams

    params: RecursiveParams

    def chunk(self, doc: DocumentEntity) -> list[ChunkEntity]:
        raise NotImplementedError("recursive: not implemented yet, see docs/chunking-guide.md#recursive")
