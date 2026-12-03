"""MultiHop-RAG -> datasets/large/10_contextual (contextual chunk headers / contextual retrieval).

609 news articles (Sept-Dec 2023) from many outlets, and multi-hop queries that
name the outlet and the date ("as reported by both The Verge and TechCrunch",
"published after ..."). A chunk cut from an article body no longer says which
outlet or date it came from, so queries like these need the document's
title/source/date prepended to each chunk: what contextual retrieval does.

Corpus: one document per article, text = body exactly; title, source,
published_at, category, url and author in "title" and meta. All 609 articles
are kept (unused ones are natural distractors).

Evidence: each evidence_list fact, located in the body of the article with the
same title: exact find first, then a search that ignores whitespace runs and
curly-vs-straight quotes/dashes, mapped back to exact offsets. Facts that
can't be located are dropped (counted in skipped); a question with none left
is dropped. null_query -> "unanswerable". scope = "corpus".
"""

import argparse
import json
import re

from common import RAW, Writer, download, sample, short_id

BASE = "https://huggingface.co/datasets/yixuantt/MultiHopRAG/resolve/main/"

# same-length character folds, so offsets in the folded text equal raw offsets
FOLD = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"',
                      "–": "-", "—": "-", " ": " "})


def normalise(text):
    """Fold quotes/dashes and collapse whitespace runs to one space.
    Returns (normalised, index map: normalised position -> raw position)."""
    folded = text.translate(FOLD)
    out, idx, prev_space = [], [], False
    for i, ch in enumerate(folded):
        if ch.isspace():
            if prev_space:
                continue
            out.append(" ")
            prev_space = True
        else:
            out.append(ch)
            prev_space = False
        idx.append(i)
    return "".join(out), idx


def locate(body, fact, cache):
    """Exact (start, text) of fact inside body, or None."""
    fact = fact.strip()
    if not fact:
        return None
    i = body.find(fact)
    if i >= 0:
        return i, fact
    if id(body) not in cache:
        cache[id(body)] = normalise(body)
    nbody, idx = cache[id(body)]
    nfact, _ = normalise(fact)
    nfact = nfact.strip()
    j = nbody.find(nfact)
    if j < 0:
        return None
    start, end = idx[j], idx[j + len(nfact) - 1] + 1
    return start, body[start:end]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-questions", type=int, default=2000,
                    help="the source has 2,556 queries; pass 2556 to keep them all")
    args = ap.parse_args()

    raw = RAW / "10_contextual__multihoprag_news"
    corpus = json.loads(download(BASE + "corpus.json", raw / "corpus.json").read_text())
    queries = json.loads(download(BASE + "MultiHopRAG.json", raw / "MultiHopRAG.json").read_text())

    w = Writer("10_contextual", strategy="contextual (document context prepended to each chunk)",
               source="MultiHop-RAG", license="ODC-BY",
               url="https://github.com/yixuantt/MultiHop-RAG", scope="corpus",
               notes="News articles from many outlets; queries name the outlet and date, which "
                     "a bare chunk of article body doesn't carry. Article metadata (title, "
                     "source, published_at, category) is in each doc's title/meta.")

    by_title = {}
    for a in corpus:
        doc_id = w.add_doc(short_id(a["title"]), a["body"], title=a["title"],
                           source=a["source"], published_at=a["published_at"],
                           category=a["category"], url=a["url"], author=a["author"])
        by_title[a["title"]] = doc_id

    cache = {}
    for n, q in enumerate(sample(queries, args.max_questions)):
        qid = "mhrag-" + short_id(q["query"])
        if q["question_type"] == "null_query":
            w.add_question(qid, q["query"], q["answer"], "unanswerable", [],
                           question_type=q["question_type"])
            continue
        ev = []
        for f in q["evidence_list"]:
            doc_id = by_title.get(f["title"])
            if doc_id is None:
                w.skip("fact: article title not in corpus")
                continue
            hit = locate(w.docs[doc_id]["text"], f["fact"], cache)
            if hit is None:
                w.skip("fact: not found in article body")
                continue
            e = w.evidence(doc_id, hit[1], hit[0])
            if e and e not in ev:
                ev.append(e)
        if not ev:
            w.skip("question: no fact located")
            continue
        w.add_question(qid, q["query"], q["answer"], "single" if len(ev) == 1 else "multi", ev,
                       question_type=q["question_type"], facts=len(q["evidence_list"]),
                       facts_located=len(ev))
    w.write()


if __name__ == "__main__":
    main()
