"""SciFact (train + dev claims) -> datasets/large/03_sentence.

5,183 scientific abstracts; each document is the abstract's sentences joined by
single spaces. Queries are scientific claims; gold evidence is the rationale
sentences an expert marked, so the unit of evidence is exactly one sentence:
what sentence chunking and sentence-window retrieval are built for. All
abstracts are kept, so most of the corpus is distractors.

Answer = SUPPORT or CONTRADICT. Claims with no evidence (NEI) become
"unanswerable", capped at ~15%.
"""

import argparse
import json
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RAW, Writer, download, sample  # noqa: E402

URL = "https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz"
UNANSWERABLE_SHARE = 0.15


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-questions", type=int, default=2000)
    args = ap.parse_args()

    raw = RAW / "03_sentence__scifact_claims"
    archive = download(URL, raw / "data.tar.gz")
    if not (raw / "data" / "corpus.jsonl").exists():
        with tarfile.open(archive) as t:
            t.extractall(raw, filter="data")

    w = Writer("03_sentence", strategy="sentence", source="SciFact (train + dev claims)",
               license="CC BY-NC 2.0", url="https://github.com/allenai/scifact",
               scope="corpus",
               notes="Doc = abstract sentences joined by single spaces. Evidence = expert "
                     "rationale sentences. Queries are claims, answers SUPPORT/CONTRADICT.")

    sent_starts = {}  # doc id -> list of sentence start offsets
    for d in read_jsonl(raw / "data" / "corpus.jsonl"):
        sents = [s.strip() for s in d["abstract"]]
        starts, pos = [], 0
        for s in sents:
            starts.append(pos)
            pos += len(s) + 1
        doc_id = str(d["doc_id"])
        w.add_doc(doc_id, " ".join(sents), title=d["title"])
        sent_starts[doc_id] = (starts, sents)

    claims = read_jsonl(raw / "data" / "claims_train.jsonl") + read_jsonl(raw / "data" / "claims_dev.jsonl")
    with_ev, nei = [], []
    for c in claims:
        evidence, labels = [], []
        for doc_id, sets in c["evidence"].items():
            if doc_id not in sent_starts:
                w.skip("evidence doc missing from corpus")
                continue
            starts, sents = sent_starts[doc_id]
            idx = sorted({i for s in sets for i in s["sentences"]})
            labels += [s["label"] for s in sets]
            evidence += [w.evidence(doc_id, sents[i], starts[i]) for i in idx]
        if evidence:
            with_ev.append((c, evidence, labels))
        elif not c["evidence"]:
            nei.append(c)

    n = args.max_questions
    n_unans = min(len(nei), round(min(n, len(with_ev) / (1 - UNANSWERABLE_SHARE)) * UNANSWERABLE_SHARE))
    for c, evidence, labels in sample(with_ev, n - n_unans):
        answer = "/".join(sorted(set(labels)))
        w.add_question(f"scifact-{c['id']}", c["claim"], answer,
                       "single" if len(evidence) == 1 else "multi", evidence,
                       cited_doc_ids=[str(x) for x in c["cited_doc_ids"]])
    for c in sample(nei, n_unans):
        w.add_question(f"scifact-{c['id']}", c["claim"], "NOT ENOUGH INFO", "unanswerable", [],
                       cited_doc_ids=[str(x) for x in c["cited_doc_ids"]])
    w.questions.sort(key=lambda q: int(q["id"].split("-")[1]))
    w.write()


if __name__ == "__main__":
    main()
