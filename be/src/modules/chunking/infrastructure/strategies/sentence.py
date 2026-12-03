from pydantic import Field

from src.modules.chunking.ports.output import IChunkingStrategy, StrategyParams
from src.modules.shared.domain.entities import ChunkEntity, DocumentEntity

from .registry import register


class SentenceParams(StrategyParams):
    sentences_per_chunk: int = Field(3, ge=1, le=50)
    overlap_sentences: int = Field(0, ge=0, description="Sentences repeated at the start of the next chunk")
    window: int = Field(
        0, ge=0, le=10, description="Sentence-window mode: return this many neighbours on each side (context span)"
    )


@register
class SentenceStrategy(IChunkingStrategy):
    """TODO: implement me. Guide: docs/chunking-guide.md#sentence

    LangChain: NLTKTextSplitter / SpacyTextSplitter for sentence boundaries (they merge sentences up
    to chunk_size); for sentences_per_chunk and window mode use nltk's
    PunktSentenceTokenizer().span_tokenize(text), which returns offsets.

    Group whole sentences into chunks; optionally index one sentence but return a window of
    neighbours.
    """

    name = "sentence"
    title = "Sentence / sentence-window"
    summary = "Group whole sentences into chunks; optionally index one sentence but return a window of neighbours."
    target_dataset = "03_sentence"
    Params = SentenceParams

    params: SentenceParams

    def chunk(self, doc: DocumentEntity) -> list[ChunkEntity]:
        raise NotImplementedError("sentence: not implemented yet, see docs/chunking-guide.md#sentence")
