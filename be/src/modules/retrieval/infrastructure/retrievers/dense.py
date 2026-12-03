import numpy as np

from src.configs import get_logger
from src.modules.retrieval.ports.output import IRetriever
from src.modules.shared.domain.entities import ChunkEntity
from src.modules.shared.ports import IEmbedder

log = get_logger(__name__)


class DenseRetriever(IRetriever):
    """Cosine similarity between the query and chunk embeddings.

    Semantic: finds paraphrases BM25 misses, but long chunks blur into an
    average meaning. Embedding a large corpus on CPU takes minutes: use
    --max-questions with document-scoped datasets, or BM25 first."""

    name = "dense"
    title = "Dense (embeddings)"
    summary = "Cosine similarity of local embeddings (bge-small). Semantic, slower to index."

    def __init__(self, embedder: IEmbedder):
        self.embedder = embedder
        self.matrix: np.ndarray | None = None

    def build(self, chunks: list[ChunkEntity]) -> None:
        log.info("embedding chunks", extra={"chunks": len(chunks), "model": self.embedder.name})
        self.matrix = self.embedder.embed([c.text for c in chunks])

    def scores(self, query: str) -> np.ndarray:
        assert self.matrix is not None, "call build() first"
        return self.matrix @ self.embedder.embed_query(query)
