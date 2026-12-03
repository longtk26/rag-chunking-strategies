"""HotpotQA (distractor, validation) -> datasets/large/09_proposition.

Multi-hop questions over Wikipedia intro paragraphs. The paragraphs are
entity-centric and lean on pronouns ("He lives in Los Angeles"), so a chunk
cut from the middle loses who it is about: the case proposition chunking
(rewrite text into self-contained facts) is meant to fix.

Corpus: every context paragraph (2 gold + 8 distractors) of the sampled
questions, one document per Wikipedia title. Text = the paragraph's sentences
joined exactly as given (they carry their own leading spaces). The title is
kept in "title", not in the text.

Evidence: the supporting-fact sentences, stripped of surrounding whitespace,
with exact offsets. Type "multi"; HotpotQA's type (bridge/comparison) and
level are in meta. scope = "corpus".
"""

import argparse

import pyarrow.parquet as pq

from common import RAW, Writer, download, sample, short_id

URL = ("https://huggingface.co/datasets/hotpotqa/hotpot_qa/resolve/main/"
       "distractor/validation-00000-of-00001.parquet")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-questions", type=int, default=2000)
    args = ap.parse_args()

    path = download(URL, RAW / "09_proposition__hotpotqa_wikipedia" / "distractor_validation.parquet")
    rows = sample(pq.read_table(path).to_pylist(), args.max_questions)

    w = Writer("09_proposition", strategy="proposition (LLM-extracted self-contained facts)",
               source="HotpotQA distractor setting, validation split", license="CC BY-SA 4.0",
               url="https://hotpotqa.github.io/", scope="corpus",
               notes="Entity-centric Wikipedia paragraphs full of pronouns. Each question needs "
                     "2+ supporting sentences, usually from two different articles. Corpus = all "
                     "gold and distractor paragraphs of the sampled questions, deduplicated by title.")

    # sentence offsets per doc: doc_id -> list of (start, raw sentence)
    sent_index = {}
    for r in rows:
        for title, sents in zip(r["context"]["title"], r["context"]["sentences"]):
            doc_id = short_id(title)
            text = "".join(sents)
            if doc_id in w.docs:
                if w.docs[doc_id]["text"] != text:
                    w.skip("same title, different paragraph (kept first)")
                continue
            w.add_doc(doc_id, text, title=title)
            offs, pos = [], 0
            for s in sents:
                offs.append((pos, s))
                pos += len(s)
            sent_index[doc_id] = offs

    for r in rows:
        ev, missing = [], 0
        for title, sid in zip(r["supporting_facts"]["title"], r["supporting_facts"]["sent_id"]):
            doc_id = short_id(title)
            offs = sent_index.get(doc_id)
            if offs is None or sid >= len(offs):
                missing += 1
                continue
            start, raw = offs[sid]
            stripped = raw.strip()
            if not stripped:
                missing += 1
                continue
            start += len(raw) - len(raw.lstrip())
            e = w.evidence(doc_id, stripped, start)
            if e is None:
                missing += 1
                continue
            if e not in ev:
                ev.append(e)
        if missing:
            w.skip("supporting fact out of range or not in kept paragraph")
        if not ev:
            w.skip("question with no locatable supporting fact")
            continue
        w.add_question("hotpot-" + r["id"], r["question"], r["answer"],
                       "multi" if len(ev) > 1 else "single", ev,
                       hotpot_type=r["type"], level=r["level"],
                       titles=sorted(set(r["supporting_facts"]["title"])))
    w.write()


if __name__ == "__main__":
    main()
