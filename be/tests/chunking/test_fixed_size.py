from itertools import pairwise

import pytest
from pydantic import ValidationError

from src.modules.chunking.infrastructure.strategies.fixed_size import FixedSizeParams, FixedSizeStrategy
from src.modules.shared.domain.entities import DocumentEntity

TEXT = " ".join(f"word{i:03d}" for i in range(200))  # 200 words of 7 chars + spaces = 1599 chars


def run(fake_deps, **params):
    return FixedSizeStrategy(FixedSizeParams(**params), fake_deps).chunk(DocumentEntity(id="d", text=TEXT))


def test_chunks_never_exceed_size(fake_deps):
    for c in run(fake_deps, size=100, overlap=0):
        assert c.end - c.start <= 100


def test_snap_keeps_words_whole(fake_deps):
    for c in run(fake_deps, size=100, overlap=10):
        assert c.text.split()[0].startswith("word") and len(c.text.split()[-1]) == 7


def test_overlap_repeats_text(fake_deps):
    chunks = run(fake_deps, size=200, overlap=50, snap_to_whitespace=False)
    for a, b in pairwise(chunks):
        assert b.start < a.end, "consecutive chunks must overlap"


def test_no_overlap_tiles_the_text(fake_deps):
    chunks = run(fake_deps, size=200, overlap=0, snap_to_whitespace=False)
    assert all(a.end <= b.start for a, b in pairwise(chunks)), "no overlap"
    assert chunks[0].start == 0 and chunks[-1].end == len(TEXT), "first and last characters covered"


def test_words_unit(fake_deps):
    chunks = run(fake_deps, size=50, overlap=10, unit="words")
    assert [len(c.text.split()) for c in chunks[:-1]] == [50] * (len(chunks) - 1)
    assert chunks[1].text.split()[0] == "word040"  # 50 - 10 overlap


def test_overlap_must_be_smaller_than_size():
    with pytest.raises(ValidationError):
        FixedSizeParams(size=100, overlap=100)
