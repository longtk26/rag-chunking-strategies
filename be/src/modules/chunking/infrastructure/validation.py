"""The contract every strategy's output must meet.

Used by the contract tests (tests/chunking/test_strategy_contract.py), the
preview endpoint (problems are shown in the UI) and the evaluation runner
(a run fails fast on broken chunks instead of producing wrong metrics).
"""

from src.modules.chunking.ports.output import IChunkingStrategy
from src.modules.shared.domain.entities import ChunkEntity, DocumentEntity


def covered_chars(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Merge overlapping/adjacent spans."""
    merged: list[tuple[int, int]] = []
    for s, e in sorted(spans):
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))
    return merged


def validate_chunks(
    strategy: type[IChunkingStrategy] | IChunkingStrategy,
    doc: DocumentEntity,
    chunks: list[ChunkEntity],
    max_problems: int = 10,
) -> list[str]:
    """Return a list of human-readable problems ([] = valid)."""
    problems: list[str] = []
    n = len(doc.text)

    def add(msg: str):
        if len(problems) < max_problems:
            problems.append(msg)

    if doc.text.strip() and not chunks:
        add("no chunks for a non-empty document")
        return problems

    for i, c in enumerate(chunks):
        tag = f"chunk {i}"
        if c.doc_id != doc.id:
            add(f"{tag}: doc_id {c.doc_id!r} != {doc.id!r}")
        if c.index != i:
            add(f"{tag}: index is {c.index}, expected {i} (indexes are 0..n-1 in list order)")
        if c.end > n:
            add(f"{tag}: end {c.end} is past the end of the document ({n})")
        cs, ce = c.returned_span
        if cs < 0 or ce > n:
            add(f"{tag}: context span [{cs}, {ce}) is outside the document")
        if not c.text.strip():
            add(f"{tag}: text is empty or whitespace")
        if not strategy.rewrites_text and c.text != doc.text[c.start : c.end]:
            add(f"{tag}: text != doc.text[{c.start}:{c.end}] (set rewrites_text = True if intended)")

    # coverage: the spans should cover (nearly) all non-whitespace characters
    total = sum(1 for ch in doc.text if not ch.isspace())
    if total:
        covered = 0
        for s, e in covered_chars([(c.start, min(c.end, n)) for c in chunks]):
            covered += sum(1 for ch in doc.text[s:e] if not ch.isspace())
        share = covered / total
        if share < strategy.min_coverage:
            add(f"coverage {share:.1%} < {strategy.min_coverage:.0%}: some text is in no chunk")
    return problems
