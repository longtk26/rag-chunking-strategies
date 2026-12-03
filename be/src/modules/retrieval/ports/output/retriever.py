from abc import ABC, abstractmethod
from typing import ClassVar

import numpy as np

from src.modules.shared.domain.entities import ChunkEntity


class IRetriever(ABC):
    """Index chunks once, then answer queries with the best chunk positions.

    Also a Strategy: the evaluation runner picks one by name, like chunkers.
    """

    name: ClassVar[str]
    title: ClassVar[str]
    summary: ClassVar[str]

    @abstractmethod
    def build(self, chunks: list[ChunkEntity]) -> None:
        """Index chunk.text for every chunk; positions in this list are the ids."""

    @abstractmethod
    def scores(self, query: str) -> np.ndarray:
        """Score of every indexed chunk for the query (higher = better)."""

    def search(self, query: str, k: int, allowed: np.ndarray | None = None) -> list[tuple[int, float]]:
        """Top-k (position, score). `allowed` is a boolean mask over positions
        (document-scoped datasets restrict retrieval to one document)."""
        s = self.scores(query).astype(np.float64, copy=True)
        if allowed is not None:
            s[~allowed] = -np.inf
        k = min(k, int(np.isfinite(s).sum()))
        if k <= 0:
            return []
        top = np.argpartition(-s, k - 1)[:k]
        top = top[np.argsort(-s[top], kind="stable")]
        return [(int(i), float(s[i])) for i in top]
