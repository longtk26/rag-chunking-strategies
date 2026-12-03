"""The Strategy interface every chunker implements.

    Context  = the code that needs chunks (evaluation runner, preview endpoint)
    Strategy = IChunkingStrategy: one algorithm, interchangeable at run time
    Concrete = FixedSizeStrategy, RecursiveStrategy, SemanticStrategy, ...

The context only ever calls `strategy.chunk(doc)`. It never knows which
algorithm runs, so adding a strategy never changes the evaluation code.

Read docs/chunking-guide.md before implementing one.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from typing import ClassVar

from pydantic import BaseModel, ConfigDict

from src.modules.shared.domain.entities import ChunkEntity, DocumentEntity
from src.modules.shared.ports import ILLM, IEmbedder


class StrategyParams(BaseModel):
    """Base class for a strategy's settings. Subclass it with typed fields and
    defaults; the UI builds its form from this model's JSON schema, and bad
    values are rejected (400) before the strategy runs."""

    model_config = ConfigDict(extra="forbid")


@dataclass
class StrategyDeps:
    """Heavy collaborators a strategy may need, created only on first use."""

    embedder_factory: Callable[[], IEmbedder]
    llm_factory: Callable[[], ILLM]

    @property
    def embedder(self) -> IEmbedder:
        return self.embedder_factory()

    @property
    def llm(self) -> ILLM:
        return self.llm_factory()


class IChunkingStrategy(ABC):
    # --- describe the strategy (shown in the API and the UI) ---
    name: ClassVar[str]  # registry key, e.g. "fixed_size"
    title: ClassVar[str]  # "Fixed-size"
    summary: ClassVar[str]  # one sentence
    target_dataset: ClassVar[str] = ""  # the dataset built to stress it, e.g. "01_fixed_size"
    Params: ClassVar[type[StrategyParams]] = StrategyParams
    # --- contract knobs checked by validate_chunks() ---
    rewrites_text: ClassVar[bool] = False  # True if chunk.text may differ from doc.text[start:end]
    min_coverage: ClassVar[float] = 0.95  # share of the doc's non-space chars the chunk spans must cover

    def __init__(self, params: StrategyParams, deps: StrategyDeps):
        self.params = params
        self.deps = deps

    @abstractmethod
    def chunk(self, doc: DocumentEntity) -> list[ChunkEntity]:
        """Split one document into chunks, in reading order, index 0..n-1."""

    def chunk_many(self, docs: Iterable[DocumentEntity]) -> Iterator[ChunkEntity]:
        """Chunk several documents. Override to batch work across documents
        (one embedding call or one LLM batch for many documents)."""
        for doc in docs:
            yield from self.chunk(doc)

    # --- helpers for implementations ---
    @staticmethod
    def make_chunk(doc: DocumentEntity, index: int, start: int, end: int, **kwargs) -> ChunkEntity:
        """A verbatim chunk: text = doc.text[start:end]. Pass text=... to
        override (contextual/proposition), context_start/context_end for a
        bigger returned span, meta={...} for anything else."""
        kwargs.setdefault("text", doc.text[start:end])
        return ChunkEntity(doc_id=doc.id, index=index, start=start, end=end, **kwargs)
