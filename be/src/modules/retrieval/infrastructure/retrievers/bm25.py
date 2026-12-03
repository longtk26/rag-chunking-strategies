import re
from array import array

import numpy as np
from scipy import sparse

from src.modules.retrieval.ports.output import IRetriever
from src.modules.shared.domain.entities import ChunkEntity

_TOKEN = re.compile(r"[a-z0-9]+")
STOPWORDS = frozenset(
    "a an and are as at be but by for from has have he her his i in is it its of on or she that the their "
    "them they this to was were what when where which who why will with you your how does did do".split()
)


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if t not in STOPWORDS]


class BM25Retriever(IRetriever):
    """Okapi BM25 on a sparse matrix.

    score(q, d) = sum over query terms t of
        idf(t) * tf(t,d) * (k1 + 1) / (tf(t,d) + k1 * (1 - b + b * len(d) / avg_len))

    The per-(term, chunk) weight is precomputed once in build(); a query is
    then one column slice and a row sum. Lexical: it rewards exact words, so
    it favours chunks that repeat the question's terms."""

    name = "bm25"
    title = "BM25 (lexical)"
    summary = "Keyword matching with term-frequency saturation and length normalisation. Fast, no model."

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.vocab: dict[str, int] = {}
        self.weights: sparse.csc_matrix | None = None

    def build(self, chunks: list[ChunkEntity]) -> None:
        rows, cols, tfs = array("i"), array("i"), array("f")
        lengths = np.zeros(len(chunks), dtype=np.float32)
        for i, c in enumerate(chunks):
            toks = tokenize(c.text)
            lengths[i] = len(toks)
            counts: dict[int, int] = {}
            for t in toks:
                tid = self.vocab.setdefault(t, len(self.vocab))
                counts[tid] = counts.get(tid, 0) + 1
            for tid, tf in counts.items():
                rows.append(i)
                cols.append(tid)
                tfs.append(tf)
        n_docs, n_terms = len(chunks), len(self.vocab)
        rows_np = np.frombuffer(rows, dtype=np.int32)
        cols_np = np.frombuffer(cols, dtype=np.int32)
        tf_np = np.frombuffer(tfs, dtype=np.float32)
        df = np.bincount(cols_np, minlength=n_terms).astype(np.float32)
        idf = np.log1p((n_docs - df + 0.5) / (df + 0.5)).astype(np.float32)
        avg = float(lengths.mean()) if n_docs else 1.0
        norm = self.k1 * (1 - self.b + self.b * lengths / max(avg, 1e-9))
        w = idf[cols_np] * tf_np * (self.k1 + 1) / (tf_np + norm[rows_np])
        self.weights = sparse.csc_matrix((w, (rows_np, cols_np)), shape=(n_docs, n_terms), dtype=np.float32)

    def scores(self, query: str) -> np.ndarray:
        assert self.weights is not None, "call build() first"
        ids = sorted({self.vocab[t] for t in tokenize(query) if t in self.vocab})
        if not ids:
            return np.zeros(self.weights.shape[0], dtype=np.float32)
        return np.asarray(self.weights[:, ids].sum(axis=1)).ravel()


__all__ = ["BM25Retriever", "tokenize"]
