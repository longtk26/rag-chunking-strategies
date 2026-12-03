import pytest

from src.modules.evaluation.domain.metrics import (
    DocSpan,
    aggregate,
    merge,
    overlap,
    paired_bootstrap,
    score_question,
)


def test_merge_joins_overlaps_and_touching():
    assert merge([(5, 10), (0, 3), (3, 4), (8, 12)]) == [(0, 4), (5, 12)]


def test_overlap():
    assert overlap([(0, 10), (20, 30)], [(5, 25)]) == 10


def test_perfect_retrieval():
    s = score_question([DocSpan("d", 100, 200)], [DocSpan("d", 100, 200)])
    assert (s.recall, s.precision, s.iou, s.hit, s.complete, s.reciprocal_rank) == (1, 1, 1, True, True, 1)


def test_chunk_larger_than_evidence():
    s = score_question([DocSpan("d", 100, 200)], [DocSpan("d", 0, 1000)])
    assert s.recall == 1 and s.precision == pytest.approx(0.1) and s.complete


def test_evidence_cut_in_half_by_a_chunk_boundary():
    s = score_question([DocSpan("d", 100, 200)], [DocSpan("d", 150, 400)])
    assert s.recall == pytest.approx(0.5) and s.hit and not s.complete


def test_wrong_document_scores_zero():
    s = score_question([DocSpan("a", 0, 100)], [DocSpan("b", 0, 100)])
    assert s.recall == 0 and s.reciprocal_rank == 0 and not s.hit


def test_rank_of_first_match():
    ev = [DocSpan("d", 100, 200)]
    s = score_question(ev, [DocSpan("d", 500, 600), DocSpan("d", 90, 210)])
    assert s.reciprocal_rank == pytest.approx(0.5)


def test_overlapping_chunks_are_not_double_counted():
    s = score_question([DocSpan("d", 0, 100)], [DocSpan("d", 0, 100), DocSpan("d", 50, 150)])
    assert s.retrieved_chars == 150 and s.precision == pytest.approx(100 / 150)


def test_multi_evidence_complete_needs_all_items():
    ev = [DocSpan("d", 0, 100), DocSpan("e", 0, 100)]
    s = score_question(ev, [DocSpan("d", 0, 100)])
    assert s.recall == pytest.approx(0.5) and s.hit and not s.complete


def test_aggregate_has_ci():
    scores = [score_question([DocSpan("d", 0, 10)], [DocSpan("d", 0, 10)]) for _ in range(5)]
    agg = aggregate(scores)
    assert agg["recall"] == 1 and agg["recall_ci"] == [1, 1] and agg["n"] == 5


def test_paired_bootstrap_detects_a_clear_improvement():
    a, b = [0.2] * 50, [0.8] * 50
    r = paired_bootstrap(a, b)
    assert r["mean_diff"] == pytest.approx(0.6) and r["p_better"] == 1 and r["wins"] == 50
