import zlib

import numpy as np

from src.modules.retrieval.ports.output import IRetriever
from src.modules.shared.domain.entities import ChunkEntity


class RandomRetriever(IRetriever):
    """Floor baseline: random scores (seeded per query, so runs repeat).

    Any real retriever must beat it by a wide margin. Its recall is roughly
    k x chunk length / document length: the share of text you'd hit by luck."""

    name = "random"
    title = "Random (floor baseline)"
    summary = "Random chunks. Whatever you build must beat this by a wide margin."

    def __init__(self, seed: int = 13):
        self.seed = seed
        self.n = 0

    def build(self, chunks: list[ChunkEntity]) -> None:
        self.n = len(chunks)

    def scores(self, query: str) -> np.ndarray:
        rng = np.random.default_rng([self.seed, zlib.crc32(query.encode())])
        return rng.random(self.n)
