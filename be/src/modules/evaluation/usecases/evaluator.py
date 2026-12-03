"""The evaluation loop, free of HTTP and database concerns.

Used by RunEvaluationUsecase (API + CLI) and directly by `scripts/eval.py
--no-save`. Steps: sample questions -> chunk -> validate -> index ->
retrieve top-k per question -> score -> aggregate.
"""

import random
import time
from collections.abc import Callable

import numpy as np

from src.configs import get_logger
from src.libs.exceptions import BadRequestException, ErrorCode
from src.modules.chunking.infrastructure.validation import validate_chunks
from src.modules.chunking.ports.output import IChunkingStrategy
from src.modules.evaluation.domain.metrics import (
    DocSpan,
    QuestionScore,
    aggregate,
    mean,
    percentile,
    score_question,
)
from src.modules.retrieval.ports.output import IRetriever
from src.modules.shared.domain.entities import (
    ChunkEntity,
    DatasetEntity,
    DocumentEntity,
    EvalConfigEntity,
    QuestionEntity,
    QuestionResultEntity,
    RetrievedChunkEntity,
)

log = get_logger(__name__)
OVERSAMPLE = 4  # fetch k*4 candidates, then drop duplicates of the same returned span


def sample_questions(questions: list[QuestionEntity], n: int | None, seed: int) -> list[QuestionEntity]:
    if not n or len(questions) <= n:
        return list(questions)
    idx = sorted(random.Random(seed).sample(range(len(questions)), n))
    return [questions[i] for i in idx]


class Evaluator:
    def __init__(self, strategy: IChunkingStrategy, retriever: IRetriever):
        self.strategy = strategy
        self.retriever = retriever

    def run(
        self,
        cfg: EvalConfigEntity,
        dataset: DatasetEntity,
        docs: dict[str, DocumentEntity],
        questions: list[QuestionEntity],
        on_progress: Callable[[float], None] = lambda p: None,
    ) -> tuple[dict, list[QuestionResultEntity]]:
        timings: dict[str, float] = {}
        qs = sample_questions(questions, cfg.max_questions, cfg.seed)
        scope = dataset.scope

        # 1. which documents to index
        if scope == "document":
            wanted = {d for q in qs for d in q.doc_ids}
            index_docs = [docs[d] for d in docs if d in wanted]
        else:
            index_docs = list(docs.values())
        log.info(
            "eval start",
            extra={
                "dataset": cfg.dataset,
                "strategy": cfg.strategy,
                "retriever": cfg.retriever,
                "questions": len(qs),
                "docs": len(index_docs),
                "scope": scope,
            },
        )

        # 2. chunk + validate (fail fast: broken chunks would give wrong metrics)
        t = time.perf_counter()
        try:
            chunks = list(self.strategy.chunk_many(index_docs))
        except NotImplementedError as e:
            raise BadRequestException(str(e), ErrorCode.STRATEGY_NOT_IMPLEMENTED) from e
        timings["chunk_s"] = time.perf_counter() - t
        self._validate(index_docs, chunks)
        on_progress(0.15)

        # 3. index
        t = time.perf_counter()
        self.retriever.build(chunks)
        timings["index_s"] = time.perf_counter() - t
        on_progress(0.3)

        # 4. retrieve + score
        chunk_doc = np.array([c.doc_id for c in chunks], dtype=object)
        masks: dict[frozenset, np.ndarray] = {}
        results: list[QuestionResultEntity] = []
        scores: list[tuple[str, QuestionScore]] = []
        t = time.perf_counter()
        step = max(1, len(qs) // 20)
        for i, q in enumerate(qs):
            allowed = None
            if scope == "document":
                key = frozenset(q.doc_ids)
                if key not in masks:
                    masks[key] = np.isin(chunk_doc, list(key))
                allowed = masks[key]
            retrieved = self._top_k(q.question, cfg.k, allowed, chunks)
            res = QuestionResultEntity(
                question_id=q.id,
                question=q.question,
                answer=q.answer,
                type=q.type,
                evidence=q.evidence,
                retrieved=retrieved,
                retrieved_chars=sum(r.end - r.start for r in retrieved),
            )
            if q.type != "unanswerable" and q.evidence:
                s = score_question(
                    [DocSpan(e.doc, e.start, e.end) for e in q.evidence],
                    [DocSpan(r.doc_id, r.start, r.end) for r in retrieved],
                )
                res.recall, res.precision, res.iou = round(s.recall, 4), round(s.precision, 4), round(s.iou, 4)
                res.hit, res.complete, res.reciprocal_rank = s.hit, s.complete, round(s.reciprocal_rank, 4)
                res.retrieved_chars = s.retrieved_chars
                scores.append((q.type, s))
            results.append(res)
            if i % step == 0:
                on_progress(0.3 + 0.65 * (i + 1) / len(qs))
        timings["search_s"] = time.perf_counter() - t

        # 5. aggregate
        by_type: dict[str, list[QuestionScore]] = {}
        for qtype, s in scores:
            by_type.setdefault(qtype, []).append(s)
        text_lens = [len(c.text) for c in chunks]
        span_lens = [c.returned_span[1] - c.returned_span[0] for c in chunks]
        metrics = {
            "scope": scope,
            "k": cfg.k,
            "overall": aggregate([s for _, s in scores]),
            "by_type": {t: aggregate(v, with_ci=False) for t, v in sorted(by_type.items())},
            "counts": {
                "questions": len(qs),
                "answerable": len(scores),
                "unanswerable": len(qs) - len(scores),
                "docs_indexed": len(index_docs),
            },
            "chunks": {
                "count": len(chunks),
                "per_doc": round(len(chunks) / max(1, len(index_docs)), 2),
                "text_chars_mean": round(mean(text_lens), 1),
                "text_chars_p50": round(percentile(text_lens, 50), 1),
                "text_chars_p95": round(percentile(text_lens, 95), 1),
                "text_chars_max": max(text_lens, default=0),
                "returned_chars_mean": round(mean(span_lens), 1),
            },
            "timings": {k: round(v, 3) for k, v in timings.items()}
            | {"search_ms_per_query": round(1000 * timings["search_s"] / max(1, len(qs)), 3)},
        }
        on_progress(1.0)
        log.info(
            "eval done",
            extra={
                "dataset": cfg.dataset,
                "strategy": cfg.strategy,
                "recall": metrics["overall"].get("recall"),
                "chunks": len(chunks),
                **metrics["timings"],
            },
        )
        return metrics, results

    def _top_k(
        self, query: str, k: int, allowed: np.ndarray | None, chunks: list[ChunkEntity]
    ) -> list[RetrievedChunkEntity]:
        out: list[RetrievedChunkEntity] = []
        seen: set[tuple[str, int, int]] = set()
        for pos, score in self.retriever.search(query, k * OVERSAMPLE, allowed):
            c = chunks[pos]
            s, e = c.returned_span
            if (c.doc_id, s, e) in seen:
                continue  # e.g. two children of the same parent: the LLM would read it once
            seen.add((c.doc_id, s, e))
            out.append(
                RetrievedChunkEntity(
                    rank=len(out) + 1, score=round(score, 5), doc_id=c.doc_id, chunk_index=c.index, start=s, end=e
                )
            )
            if len(out) == k:
                break
        return out

    def _validate(self, docs: list[DocumentEntity], chunks: list[ChunkEntity]) -> None:
        by_doc: dict[str, list[ChunkEntity]] = {}
        for c in chunks:
            by_doc.setdefault(c.doc_id, []).append(c)
        known = {d.id for d in docs}
        stray = set(by_doc) - known
        problems = [f"chunks for unknown doc ids: {sorted(stray)[:3]}"] if stray else []
        for d in docs:
            for p in validate_chunks(self.strategy, d, by_doc.get(d.id, []), max_problems=3):
                problems.append(f"{d.id}: {p}")
            if len(problems) >= 10:
                break
        if problems:
            raise BadRequestException(
                f"Strategy '{self.strategy.name}' produced invalid chunks: {problems[0]}",
                ErrorCode.INVALID_CHUNKS,
                {"problems": problems[:10]},
            )
