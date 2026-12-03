from functools import lru_cache

import numpy as np

from src.configs import config, get_logger
from src.modules.shared.ports import IEmbedder

log = get_logger(__name__)


class FastEmbedEmbedder(IEmbedder):
    """Local ONNX embeddings (no GPU, no API key). The model (~130 MB for
    bge-small) downloads to the fastembed cache on first use."""

    def __init__(self, model_name: str | None = None, batch_size: int = 64):
        from fastembed import TextEmbedding  # imported lazily: heavy, optional

        self.model_name = model_name or config.embed_model
        self.batch_size = batch_size
        log.info("loading embedding model", extra={"model": self.model_name})
        self._model = TextEmbedding(self.model_name)

    @property
    def name(self) -> str:
        return self.model_name

    def embed(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, 0), dtype=np.float32)
        vecs = np.asarray(list(self._model.embed(texts, batch_size=self.batch_size)), dtype=np.float32)
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        return vecs / np.maximum(norms, 1e-12)

    def embed_query(self, text: str) -> np.ndarray:
        vec = np.asarray(next(iter(self._model.query_embed(text))), dtype=np.float32)
        return vec / max(float(np.linalg.norm(vec)), 1e-12)


@lru_cache(maxsize=2)
def get_embedder(model_name: str | None = None) -> IEmbedder:
    """One model instance per process: loading takes a few seconds."""
    return FastEmbedEmbedder(model_name)
