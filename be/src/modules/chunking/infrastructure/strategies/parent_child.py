from typing import Literal

from pydantic import Field

from src.modules.chunking.ports.output import IChunkingStrategy, StrategyParams
from src.modules.shared.domain.entities import ChunkEntity, DocumentEntity

from .registry import register


class ParentChildParams(StrategyParams):
    parent_mode: Literal["section", "fixed"] = Field(
        "section", description="Parents = numbered sections, or fixed windows"
    )
    parent_chars: int = Field(
        2500, ge=200, le=50000, description="Max parent length (fixed mode, or to split huge sections)"
    )
    child_chars: int = Field(300, ge=50, le=5000)
    child_overlap: int = Field(50, ge=0)


@register
class ParentChildStrategy(IChunkingStrategy):
    """TODO: implement me. Guide: docs/chunking-guide.md#parent-child

    LangChain: two RecursiveCharacterTextSplitters (parent_splitter, child_splitter), the mechanism
    inside ParentDocumentRetriever (langchain_classic.retrievers); set context_start/context_end to
    the parent span.

    Index small child chunks for precise matching, but return their parent section (context span) so
    the LLM sees the clause with its surroundings.
    """

    name = "parent_child"
    title = "Hierarchical (parent-child)"
    summary = (
        "Index small child chunks for precise matching, but return their parent section (context "
        "span) so the LLM sees the clause with its surroundings."
    )
    target_dataset = "08_hierarchical"
    Params = ParentChildParams

    params: ParentChildParams

    def chunk(self, doc: DocumentEntity) -> list[ChunkEntity]:
        raise NotImplementedError("parent_child: not implemented yet, see docs/chunking-guide.md#parent-child")
