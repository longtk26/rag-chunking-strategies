from pydantic import Field

from src.modules.chunking.ports.output import IChunkingStrategy, StrategyParams
from src.modules.shared.domain.entities import ChunkEntity, DocumentEntity

from .registry import register


class TableParams(StrategyParams):
    rows_per_chunk: int = Field(5, ge=1, le=200)
    repeat_header: bool = Field(True, description="Prepend the header row to every table chunk (rewrites text)")
    text_chunk_chars: int = Field(800, ge=100, description="Chunk size for the paragraphs around the table")


@register
class TableStrategy(IChunkingStrategy):
    """TODO: implement me. Guide: docs/chunking-guide.md#table

    LangChain: no table splitter exists. RecursiveCharacterTextSplitter with separators that prefer
    rows ('\n| '), then to_chunks(..., text_override=...) to prepend the header row.

    Keep table rows intact and repeat the header row in every table chunk, so a row like '| 2019 |
    4.2 |' still says what its columns mean; chunk the prose around it separately.
    """

    name = "table"
    title = "Tabular"
    summary = (
        "Keep table rows intact and repeat the header row in every table chunk, so a row like '| "
        "2019 | 4.2 |' still says what its columns mean; chunk the prose around it separately."
    )
    target_dataset = "07_tabular"
    Params = TableParams
    rewrites_text = True  # when repeat_header is on

    params: TableParams

    def chunk(self, doc: DocumentEntity) -> list[ChunkEntity]:
        raise NotImplementedError("table: not implemented yet, see docs/chunking-guide.md#table")
