from typing import Literal

from pydantic import Field

from src.modules.chunking.ports.output import IChunkingStrategy, StrategyParams
from src.modules.shared.domain.entities import ChunkEntity, DocumentEntity

from .registry import register


class ContextualParams(StrategyParams):
    mode: Literal["metadata", "llm"] = Field("metadata", description="'llm' costs one LLM call per chunk (cached)")
    chunk_size: int = Field(800, ge=50, le=20000)
    overlap: int = Field(100, ge=0)


@register
class ContextualStrategy(IChunkingStrategy):
    """TODO: implement me. Guide: docs/chunking-guide.md#contextual

    LangChain: RecursiveCharacterTextSplitter for the base chunks; llm mode:
    ChatPromptTemplate.from_messages([system: document, human: chunk]) | as_lc_llm(self.deps.llm),
    .batch(...).

    Prepend document context to each chunk before indexing: the title/source/date (metadata mode) or
    an LLM-written sentence situating the chunk in its document (llm mode).
    """

    name = "contextual"
    title = "Contextual (document context)"
    summary = (
        "Prepend document context to each chunk before indexing: the title/source/date (metadata "
        "mode) or an LLM-written sentence situating the chunk in its document (llm mode)."
    )
    target_dataset = "10_contextual"
    Params = ContextualParams
    rewrites_text = True  # a context header is prepended

    params: ContextualParams

    def chunk(self, doc: DocumentEntity) -> list[ChunkEntity]:
        raise NotImplementedError("contextual: not implemented yet, see docs/chunking-guide.md#contextual")
