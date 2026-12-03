"""SQuAD v2 (validation) -> datasets/large/01_fixed_size.

One document per Wikipedia article, its paragraphs joined by a single space and
every newline turned into a space: the text gives a fixed-size chunker no
structural signal at all, so where a chunk is cut is pure luck (overlap matters).

Evidence = the sentence holding the answer. Impossible questions (SQuAD v2's
plausible-but-unanswerable ones) become "unanswerable", capped at ~15%.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RAW, Writer, download, sample, sentence_at  # noqa: E402

URL = "https://huggingface.co/datasets/rajpurkar/squad_v2/resolve/main/squad_v2/validation-00000-of-00001.parquet"
UNANSWERABLE_SHARE = 0.15


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-questions", type=int, default=2000)
    args = ap.parse_args()

    import pyarrow.parquet as pq

    rows = pq.read_table(download(URL, RAW / "01_fixed_size__squad_v2_wikipedia" / "validation.parquet")).to_pylist()

    w = Writer("01_fixed_size", strategy="fixed_size", source="SQuAD v2 (validation split)",
               license="CC BY-SA 4.0", url="https://huggingface.co/datasets/rajpurkar/squad_v2",
               scope="corpus",
               notes="Articles flattened to one line (no paragraph breaks). Evidence is the "
                     "sentence containing the answer; 'boundary' = evidence sentence > 200 chars.")

    # Build articles: paragraphs in order of first appearance, joined by one space.
    articles, offsets = {}, {}  # title -> list of contexts; (title, context) -> offset
    for r in rows:
        paras = articles.setdefault(r["title"], [])
        if r["context"] not in paras:
            paras.append(r["context"])
    for title, paras in articles.items():
        parts, pos = [], 0
        for p in paras:
            flat = p.replace("\r", " ").replace("\n", " ")  # same length, offsets stay valid
            offsets[(title, p)] = pos
            parts.append(flat)
            pos += len(flat) + 1
        w.add_doc(title, " ".join(parts), title=title.replace("_", " "))

    answerable, impossible = [], []
    for r in rows:
        if not r["answers"]["text"]:
            impossible.append(r)
            continue
        text = w.docs[r["title"]]["text"]
        answer = r["answers"]["text"][0]
        at = offsets[(r["title"], r["context"])] + r["answers"]["answer_start"][0]
        if text[at:at + len(answer)] != answer.replace("\n", " "):
            w.skip("answer offset mismatch")
            continue
        start, sent = sentence_at(text, at)
        if not (start <= at and at + len(answer) <= start + len(sent)):
            w.skip("answer crosses a sentence boundary")
            continue
        answerable.append((r, answer, start, sent))

    n = args.max_questions
    n_unans = min(len(impossible), round(n * UNANSWERABLE_SHARE))
    picked_a = sample(answerable, n - n_unans)
    picked_u = sample(impossible, n_unans)

    for r, answer, start, sent in picked_a:
        qtype = "single" if len(sent) <= 200 else "boundary"
        w.add_question(r["id"], r["question"], answer, qtype,
                       [w.evidence(r["title"], sent, start)], squad_title=r["title"])
    for r in picked_u:
        w.add_question(r["id"], r["question"], "Not answerable from the corpus.",
                       "unanswerable", [], squad_title=r["title"])
    w.write()


if __name__ == "__main__":
    main()
