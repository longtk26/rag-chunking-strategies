from pydantic import Field

from src.modules.chunking.ports.output import IChunkingStrategy, StrategyParams
from src.modules.shared.domain.entities import ChunkEntity, DocumentEntity

from .registry import register


class PropositionParams(StrategyParams):
    max_paragraph_chars: int = Field(2000, ge=200, description="Longer paragraphs are sent in pieces")
    return_paragraph: bool = Field(
        True, description="Context span = the source paragraph (False: the proposition's own span)"
    )


@register
class PropositionStrategy(IChunkingStrategy):
    """TODO: implement me. Guide: docs/chunking-guide.md#proposition

    LangChain: an LCEL chain ChatPromptTemplate | as_lc_llm(self.deps.llm), run with
    chain.batch(...) over paragraphs (ChatAnthropic(...).with_structured_output(...) in a notebook).

    Ask an LLM to rewrite each paragraph into atomic, self-contained facts ('Marie Curie won...'
    instead of 'She won...'); index each fact, return its source paragraph.
    """

    name = "proposition"
    title = "Proposition (LLM)"
    summary = (
        "Ask an LLM to rewrite each paragraph into atomic, self-contained facts ('Marie Curie "
        "won...' instead of 'She won...'); index each fact, return its source paragraph."
    )
    target_dataset = "09_proposition"
    Params = PropositionParams
    rewrites_text = True  # propositions are rewritten text

    params: PropositionParams

    def chunk(self, doc: DocumentEntity) -> list[ChunkEntity]:
        raise NotImplementedError("proposition: not implemented yet, see docs/chunking-guide.md#proposition")
