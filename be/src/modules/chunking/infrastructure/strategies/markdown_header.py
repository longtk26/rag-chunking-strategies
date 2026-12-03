from pydantic import Field

from src.modules.chunking.ports.output import IChunkingStrategy, StrategyParams
from src.modules.shared.domain.entities import ChunkEntity, DocumentEntity

from .registry import register


class MarkdownHeaderParams(StrategyParams):
    max_chunk_chars: int = Field(1500, ge=100, le=20000, description="Sections longer than this are split further")
    max_heading_level: int = Field(3, ge=1, le=6, description="Headings deeper than this do not start a new chunk")
    prepend_heading_path: bool = Field(True, description="Index the text as 'Title > Section > Sub' + body")


@register
class MarkdownHeaderStrategy(IChunkingStrategy):
    """TODO: implement me. Guide: docs/chunking-guide.md#markdown-header

    LangChain: MarkdownHeaderTextSplitter(headers_to_split_on, strip_headers=False) for sections +
    heading metadata (no offsets: locate each section), then RecursiveCharacterTextSplitter for long
    sections.

    Cut at headings so a chunk never spans two sections, keep the heading path (# > ## > ###) with
    each chunk, and split long sections further.
    """

    name = "markdown_header"
    title = "Document structure (Markdown headings)"
    summary = (
        "Cut at headings so a chunk never spans two sections, keep the heading path (# > ## > ###) "
        "with each chunk, and split long sections further."
    )
    target_dataset = "04_document_structure"
    Params = MarkdownHeaderParams
    rewrites_text = True  # when prepend_heading_path is on

    params: MarkdownHeaderParams

    def chunk(self, doc: DocumentEntity) -> list[ChunkEntity]:
        raise NotImplementedError("markdown_header: not implemented yet, see docs/chunking-guide.md#markdown-header")
