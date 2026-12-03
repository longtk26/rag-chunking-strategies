from abc import ABC, abstractmethod

import numpy as np


class IEmbedder(ABC):
    """Turns texts into vectors. Used by semantic chunking and dense retrieval."""

    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def embed(self, texts: list[str]) -> np.ndarray:
        """Return a (len(texts), dim) float32 array of L2-normalised vectors,
        so a dot product is the cosine similarity."""

    def embed_query(self, text: str) -> np.ndarray:
        """Some models embed queries differently from passages; default: same."""
        return self.embed([text])[0]
