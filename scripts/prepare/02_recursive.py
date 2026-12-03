"""Chroma chunking_evaluation (general set) -> datasets/large/02_recursive.

Five mixed corpora (chat logs, finance report, PubMed abstracts, a State of the
Union speech, Wikipedia texts) kept byte-for-byte: their paragraph and line
breaks are exactly what a recursive splitter (\\n\\n -> \\n -> ". " -> " ")
uses. The 472 questions come with excerpt references and char offsets; this
dataset was built by Chroma specifically to evaluate chunking.
"""

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RAW, Writer, download, sample  # noqa: E402

BASE = ("https://raw.githubusercontent.com/brandonstarxel/chunking_evaluation/main/"
        "chunking_evaluation/evaluation_framework/general_evaluation_data")
CORPORA = ["chatlogs", "finance", "pubmed", "state_of_the_union", "wikitexts"]
TITLES = {
    "chatlogs": "Chat logs (UltraChat sample)",
    "finance": "Finance (annual report text)",
    "pubmed": "PubMed abstracts",
    "state_of_the_union": "State of the Union address 2024",
    "wikitexts": "Wikipedia texts (WikiText sample)",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-questions", type=int, default=2000)
    args = ap.parse_args()

    raw = RAW / "02_recursive__chroma_chunking_eval"
    w = Writer("02_recursive", strategy="recursive", source="Chroma chunking_evaluation, general set",
               license="MIT", url="https://github.com/brandonstarxel/chunking_evaluation",
               scope="corpus",
               notes="Corpora kept exactly as published (paragraph and line breaks intact). "
                     "Evidence = the reference excerpts from questions_df.csv.")
    for c in CORPORA:
        path = download(f"{BASE}/corpora/{c}.md", raw / "corpora" / f"{c}.md")
        # newline="" keeps \r\n if any, so Chroma's offsets stay valid
        with open(path, encoding="utf-8", newline="") as f:
            w.add_doc(c, f.read(), title=TITLES[c])

    rows = list(csv.DictReader(open(download(f"{BASE}/questions_df.csv", raw / "questions_df.csv"),
                                    encoding="utf-8")))
    for i, r in enumerate(sample(rows, args.max_questions)):
        refs = json.loads(r["references"])
        evidence = []
        for ref in refs:
            e = w.evidence(r["corpus_id"], ref["content"], ref["start_index"])
            if e is None:
                e = w.evidence(r["corpus_id"], ref["content"])  # offset off: search instead
                if e is not None:
                    w.skip("reference offset wrong, found by search")
            if e is None:
                w.skip("reference text not in corpus")
                continue
            evidence.append(e)
        if not evidence:
            w.skip("question without usable references")
            continue
        answer = " ".join(e["text"] for e in evidence)
        w.add_question(f"chroma-{i:03d}", r["question"], answer,
                       "single" if len(evidence) == 1 else "multi", evidence,
                       corpus_id=r["corpus_id"])
    w.write()


if __name__ == "__main__":
    main()
