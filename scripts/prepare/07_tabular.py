"""TAT-QA (dev + train) -> datasets/large/07_tabular.

Each document is one annual-report excerpt: a table rendered as Markdown (first
row as the header) followed by its paragraphs, separated by blank lines. That
mix is what table-aware chunking is about: keep rows whole, repeat the header,
don't glue half a table to a paragraph.

Evidence:
  answer_from "text"        -> the related paragraphs
  answer_from "table"       -> the Markdown row lines holding the answer values
                               (span answers) or the numbers in the derivation
                               (arithmetic / count answers)
  answer_from "table-text"  -> both
Types: span -> single, multi-span -> multi, arithmetic/count -> aggregate.
scope "document": the questions never name the company.
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RAW, Writer, download, sample  # noqa: E402

BASE = "https://raw.githubusercontent.com/NExTplusplus/TAT-QA/master/dataset_raw"
TYPES = {"span": "single", "multi-span": "multi", "arithmetic": "aggregate", "count": "aggregate"}
MAX_ROWS_PER_VALUE = 3  # a value found in more rows than this is too ambiguous to be evidence
NUM = re.compile(r"\d[\d,]*\.?\d*")


def cell(s):
    return re.sub(r"\s+", " ", str(s)).strip().replace("|", "\\|")


def render(item):
    """Markdown text plus offsets of each table row line and each paragraph."""
    rows = item["table"]["table"]
    lines = ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]
    if lines:
        lines.insert(1, "|" + "---|" * len(rows[0]))
    text, row_spans = "", []
    for i, line in enumerate(lines):
        if i != 1:  # skip the separator line
            row_spans.append((len(text), line, rows[i if i == 0 else i - 1]))
        text += line + "\n"
    paras = {}
    for p in sorted(item["paragraphs"], key=lambda p: p["order"]):
        text += "\n"
        paras[str(p["order"])] = (len(text), p["text"])
        text += p["text"] + "\n"
    return text.rstrip("\n"), row_spans, paras


def norm(s):
    return re.sub(r"[\s$,%()]", "", str(s)).rstrip(":").lower()


def rows_for(values, row_spans):
    """Row lines whose cells contain one of the values (normalized match)."""
    hits = {}
    for v in values:
        nv = norm(v)
        if not nv:
            continue
        # exact cell match first; substring only when no cell equals the value
        found = [r for r in row_spans if any(nv == norm(c) for c in r[2])]
        if not found and len(nv) > 3:
            found = [r for r in row_spans if any(nv in norm(c) for c in r[2])]
        if 0 < len(found) <= MAX_ROWS_PER_VALUE:
            for r in found:
                hits[r[0]] = r
    return [hits[k] for k in sorted(hits)]


def fmt_answer(q):
    a = q["answer"]
    a = "; ".join(map(str, a)) if isinstance(a, list) else str(a)
    if q["scale"] == "percent":
        return a + "%"
    return f"{a} {q['scale']}" if q["scale"] else a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-questions", type=int, default=2000)
    args = ap.parse_args()

    items = []
    for split in ("dev", "train"):
        path = download(f"{BASE}/tatqa_dataset_{split}.json", RAW / "07_tabular__tatqa_financial_tables" / f"tatqa_dataset_{split}.json")
        items += [(split, it) for it in json.load(open(path, encoding="utf-8"))]

    w = Writer("07_tabular", strategy="tabular", source="TAT-QA (dev + train)",
               license="CC BY 4.0 (data), MIT (code)", url="https://github.com/NExTplusplus/TAT-QA",
               scope="document",
               notes="Doc = Markdown table (first row as header) + paragraphs. Table evidence = "
                     "whole row lines matched by answer values or derivation numbers.")

    rendered, pool = {}, []
    for split, it in items:
        doc_id = it["table"]["uid"]
        text, row_spans, paras = render(it)
        w.add_doc(doc_id, text, split=split)
        rendered[doc_id] = (row_spans, paras)
        pool += [(doc_id, q) for q in it["questions"]]

    for doc_id, q in sample(pool, args.max_questions):
        row_spans, paras = rendered[doc_id]
        evidence = []
        if q["answer_from"] in ("table", "table-text"):
            if q["answer_type"] in ("span", "multi-span"):
                values = q["answer"] if isinstance(q["answer"], list) else [q["answer"]]
            else:
                values = NUM.findall(q["derivation"])
            evidence += [w.evidence(doc_id, line, start) for start, line, _ in rows_for(values, row_spans)]
            if not evidence and q["answer_from"] == "table":
                w.skip("table answer: no matching row")
                continue
        if q["answer_from"] in ("text", "table-text"):
            for order in q["rel_paragraphs"]:
                if order in paras:
                    start, ptext = paras[order]
                    evidence.append(w.evidence(doc_id, ptext, start))
        if not evidence:
            w.skip("no evidence found")
            continue
        evidence.sort(key=lambda e: e["start"])
        w.add_question(q["uid"], q["question"], fmt_answer(q), TYPES[q["answer_type"]], evidence,
                       answer_type=q["answer_type"], answer_from=q["answer_from"],
                       derivation=q["derivation"], scale=q["scale"])

    w.prune_docs({e["doc"] for q in w.questions for e in q["evidence"]})
    w.write()


if __name__ == "__main__":
    main()
