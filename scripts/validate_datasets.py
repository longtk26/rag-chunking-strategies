"""Check every dataset and print a summary.

Two layouts are accepted:
  toy:   datasets/toy/NN_name/corpus/<files>  + questions.jsonl  (doc = path "corpus/x.txt")
  large: datasets/large/NN_name/corpus.jsonl  + questions.jsonl + meta.json (doc = doc id)

Checks: ids unique, required fields present, known type, every evidence span
found verbatim in its document (and at "start" when given), "unanswerable"
questions have no evidence and all others have some. Warns when a span
without "start" occurs more than once in its document.

Usage:  python3 scripts/validate_datasets.py [dataset_dir ...]
Stdlib only, Python 3.9+.
"""

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = ("id", "question", "answer", "type", "evidence")
TYPES = {
    "single",        # one span answers it
    "boundary",      # a long span a naive splitter is likely to cut
    "multi",         # needs two or more spans, possibly far apart
    "context",       # the span alone is ambiguous: needs heading or document context
    "coref",         # the span uses pronouns: needs the entity from elsewhere
    "aggregate",     # needs many rows or a computation: retrieval alone is weak
    "unanswerable",  # not in the corpus: the system should say so
}


def read_jsonl(path, errors):
    out = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if line.strip():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError as e:
                    errors.append(f"{path.name} line {n}: bad JSON ({e})")
    return out


def load_docs(ds, errors):
    if (ds / "corpus.jsonl").is_file():
        docs = {}
        for d in read_jsonl(ds / "corpus.jsonl", errors):
            if d.get("id") in docs:
                errors.append(f"duplicate doc id {d.get('id')}")
            docs[d.get("id")] = d.get("text", "")
        return docs
    if (ds / "corpus").is_dir():
        return {p.relative_to(ds).as_posix(): p.read_text(encoding="utf-8")
                for p in sorted((ds / "corpus").rglob("*"))
                if p.is_file() and not p.name.startswith(".")}
    errors.append("no corpus.jsonl or corpus/")
    return {}


def check_dataset(ds):
    errors, warnings = [], []
    docs = load_docs(ds, errors)
    if not docs:
        errors.append("corpus is empty")
    qpath = ds / "questions.jsonl"
    questions = read_jsonl(qpath, errors) if qpath.is_file() else []
    if not questions:
        errors.append("no questions")
    for qid, c in Counter(q.get("id") for q in questions).items():
        if c > 1:
            errors.append(f"duplicate question id {qid}")

    for q in questions:
        qid = q.get("id", "?")
        missing = [f for f in REQUIRED if f not in q]
        if missing:
            errors.append(f"{qid}: missing fields {missing}")
            continue
        if q["type"] not in TYPES:
            errors.append(f"{qid}: unknown type {q['type']!r}")
        ev = q["evidence"]
        if q["type"] == "unanswerable":
            if ev:
                errors.append(f"{qid}: unanswerable but has evidence")
            continue
        if not ev:
            errors.append(f"{qid}: no evidence")
        for e in ev:
            doc, text, start = e.get("doc"), e.get("text", ""), e.get("start")
            if doc not in docs:
                errors.append(f"{qid}: unknown doc {doc!r}")
                continue
            body = docs[doc]
            if start is not None:
                if body[start:start + len(text)] != text:
                    errors.append(f"{qid}: evidence not at start={start} in {doc}: {text[:60]!r}")
                continue
            hits = body.count(text)
            if hits == 0:
                errors.append(f"{qid}: evidence not found verbatim in {doc}: {text[:60]!r}")
            elif hits > 1:
                warnings.append(f"{qid}: evidence occurs {hits}x in {doc}: {text[:50]!r}")

    meta = {}
    if (ds / "meta.json").is_file():
        meta = json.loads((ds / "meta.json").read_text())
    stats = {
        "docs": len(docs),
        "chars": sum(len(t) for t in docs.values()),
        "questions": len(questions),
        "types": Counter(q.get("type") for q in questions),
        "scope": meta.get("scope", "-"),
    }
    return stats, errors, warnings


def find_datasets(args):
    if args:
        return [Path(a) for a in args]
    found = []
    for tier in ("toy", "large"):
        base = ROOT / "datasets" / tier
        if base.is_dir():
            found += sorted(p for p in base.iterdir() if p.is_dir() and p.name[:2].isdigit())
    return found


def main():
    datasets = find_datasets(sys.argv[1:])
    total_err = 0
    print(f"{'dataset':<32}{'scope':>9}{'docs':>7}{'chars':>13}{'qs':>6}  types")
    for ds in datasets:
        stats, errors, warnings = check_dataset(ds)
        name = f"{ds.parent.name}/{ds.name}"
        types = ", ".join(f"{k}:{v}" for k, v in sorted(stats["types"].items()))
        print(f"{name:<32}{stats['scope']:>9}{stats['docs']:>7}{stats['chars']:>13,}"
              f"{stats['questions']:>6}  {types}")
        for w in warnings[:5]:
            print(f"    warn  {w}")
        if len(warnings) > 5:
            print(f"    warn  ... {len(warnings) - 5} more warnings")
        for e in errors[:10]:
            print(f"    ERROR {e}")
        if len(errors) > 10:
            print(f"    ERROR ... {len(errors) - 10} more errors")
        total_err += len(errors)
    print(f"\n{len(datasets)} datasets, {total_err} errors")
    return 1 if total_err else 0


if __name__ == "__main__":
    sys.exit(main())
