"""Span-based retrieval metrics. Pure functions, no I/O.

Everything is measured in characters of the document:

    E = characters of the gold evidence spans
    R = characters of the retrieved chunks' returned spans (merged, so
        overlapping chunks are not counted twice)

    recall    = |E ∩ R| / |E|         did we fetch the evidence?
    precision = |E ∩ R| / |R|         how much of what we fetched is evidence?
    iou       = |E ∩ R| / |E ∪ R|     both at once (Jaccard)

Per evidence item (a question can have several):
    coverage(item) = |item ∩ R| / |item|
    hit       = some item has coverage >= 0.5   (found something useful)
    complete  = every item has coverage >= 0.9  (found everything needed)

Rank:
    reciprocal_rank = 1 / rank of the first chunk that "matches" an evidence
    item: the overlap is at least half of the smaller of the two. 0 if none.

Unanswerable questions have no evidence and get no retrieval metrics.
"""

import math
import random
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

Span = tuple[int, int]

HIT_COVERAGE = 0.5
COMPLETE_COVERAGE = 0.9


def merge(spans: Iterable[Span]) -> list[Span]:
    out: list[Span] = []
    for s, e in sorted(spans):
        if e <= s:
            continue
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


def length(spans: Sequence[Span]) -> int:
    return sum(e - s for s, e in spans)


def overlap(a: Sequence[Span], b: Sequence[Span]) -> int:
    """Characters shared by two MERGED span lists (two-pointer sweep)."""
    i = j = total = 0
    while i < len(a) and j < len(b):
        lo, hi = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
        if hi > lo:
            total += hi - lo
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return total


@dataclass(frozen=True)
class DocSpan:
    doc: str
    start: int
    end: int


@dataclass
class QuestionScore:
    recall: float
    precision: float
    iou: float
    hit: bool
    complete: bool
    reciprocal_rank: float
    retrieved_chars: int
    item_coverage: list[float]


def score_question(evidence: Sequence[DocSpan], retrieved: Sequence[DocSpan]) -> QuestionScore:
    """`retrieved` in rank order (best first), returned spans."""
    by_doc_ev: dict[str, list[Span]] = {}
    by_doc_ret: dict[str, list[Span]] = {}
    for e in evidence:
        by_doc_ev.setdefault(e.doc, []).append((e.start, e.end))
    for r in retrieved:
        by_doc_ret.setdefault(r.doc, []).append((r.start, r.end))
    ev = {d: merge(s) for d, s in by_doc_ev.items()}
    ret = {d: merge(s) for d, s in by_doc_ret.items()}

    ev_len = sum(length(s) for s in ev.values())
    ret_len = sum(length(s) for s in ret.values())
    inter = sum(overlap(ev[d], ret.get(d, [])) for d in ev)

    coverage = []
    for e in evidence:
        n = e.end - e.start
        coverage.append(overlap([(e.start, e.end)], ret.get(e.doc, [])) / n if n else 0.0)

    rr = 0.0
    for rank, r in enumerate(retrieved, 1):
        rlen = r.end - r.start
        if any(
            e.doc == r.doc and overlap([(e.start, e.end)], [(r.start, r.end)]) >= 0.5 * min(e.end - e.start, rlen)
            for e in evidence
        ):
            rr = 1.0 / rank
            break

    union = ev_len + ret_len - inter
    return QuestionScore(
        recall=inter / ev_len if ev_len else 0.0,
        precision=inter / ret_len if ret_len else 0.0,
        iou=inter / union if union else 0.0,
        hit=any(c >= HIT_COVERAGE for c in coverage),
        complete=bool(coverage) and all(c >= COMPLETE_COVERAGE for c in coverage),
        reciprocal_rank=rr,
        retrieved_chars=ret_len,
        item_coverage=coverage,
    )


def mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def bootstrap_ci(xs: Sequence[float], *, n: int = 1000, alpha: float = 0.05, seed: int = 13) -> tuple[float, float]:
    """95% confidence interval of the mean by resampling questions.
    If two runs' intervals don't overlap, the difference is very likely real."""
    if len(xs) < 2:
        m = mean(xs)
        return m, m
    rng = random.Random(seed)
    k = len(xs)
    means = sorted(sum(xs[rng.randrange(k)] for _ in range(k)) / k for _ in range(n))
    return means[int(n * alpha / 2)], means[min(n - 1, int(n * (1 - alpha / 2)))]


def percentile(xs: Sequence[float], p: float) -> float:
    if not xs:
        return 0.0
    s = sorted(xs)
    idx = (len(s) - 1) * p / 100
    lo, hi = math.floor(idx), math.ceil(idx)
    return s[lo] + (s[hi] - s[lo]) * (idx - lo)


METRIC_NAMES = ("recall", "precision", "iou", "hit", "complete", "mrr")


def aggregate(scores: Sequence[QuestionScore], *, with_ci: bool = True) -> dict:
    """Mean of each metric over answerable questions (+ 95% CI)."""
    cols = {
        "recall": [s.recall for s in scores],
        "precision": [s.precision for s in scores],
        "iou": [s.iou for s in scores],
        "hit": [float(s.hit) for s in scores],
        "complete": [float(s.complete) for s in scores],
        "mrr": [s.reciprocal_rank for s in scores],
    }
    out: dict = {"n": len(scores), "retrieved_chars": round(mean([s.retrieved_chars for s in scores]), 1)}
    for name, xs in cols.items():
        out[name] = round(mean(xs), 4)
        if with_ci:
            lo, hi = bootstrap_ci(xs)
            out[f"{name}_ci"] = [round(lo, 4), round(hi, 4)]
    return out


def paired_bootstrap(a: Sequence[float], b: Sequence[float], *, n: int = 2000, seed: int = 13) -> dict:
    """Compare two runs on the SAME questions (b - a). Resampling question
    pairs keeps the pairing, which is much more sensitive than comparing two
    separate confidence intervals. `p_better` = share of resamples where b > a."""
    assert len(a) == len(b), "paired comparison needs the same questions"
    diffs = [y - x for x, y in zip(a, b, strict=True)]
    if not diffs:
        return {"n": 0, "mean_diff": 0.0, "ci": [0.0, 0.0], "p_better": 0.5}
    rng = random.Random(seed)
    k = len(diffs)
    means = sorted(sum(diffs[rng.randrange(k)] for _ in range(k)) / k for _ in range(n))
    return {
        "n": k,
        "mean_diff": round(mean(diffs), 4),
        "ci": [round(means[int(n * 0.025)], 4), round(means[int(n * 0.975)], 4)],
        "p_better": round(sum(m > 0 for m in means) / n, 4),
        "wins": sum(d > 1e-9 for d in diffs),
        "losses": sum(d < -1e-9 for d in diffs),
        "ties": sum(abs(d) <= 1e-9 for d in diffs),
    }
