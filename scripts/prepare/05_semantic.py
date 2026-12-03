"""QMSum -> datasets/large/05_semantic (semantic chunking).

Long meeting transcripts (product design, academic, parliamentary committees)
that drift from topic to topic with no headings: the case semantic chunking
is meant for. Each doc keeps QMSum's gold topic segmentation in
meta.topics (char offsets), so boundary detection can be scored directly.

Questions = QMSum "specific" queries; evidence = the transcript turns in the
query's relevant span(s), keeping only turns of >= 8 words (short turns such
as "Okay ." match everywhere). Disfluency tags like {disfmarker} are removed.

Source: https://github.com/Yale-LILY/QMSum  (MIT)
"""

import argparse
import json
import re

from common import RAW, SEED, Writer, download, sample

BASE = "https://raw.githubusercontent.com/Yale-LILY/QMSum/main/data/ALL/jsonl/"
MIN_WORDS = 8


def clean(s):
    s = re.sub(r"\{[a-z_]+\}", " ", s)  # {disfmarker}, {vocalsound}, {gap} ...
    return re.sub(r"\s+", " ", s).strip()


def render(meeting):
    """Text with one 'Speaker: content' line per turn, and (start, end) per turn."""
    lines, spans, pos = [], [], 0
    for t in meeting["meeting_transcripts"]:
        line = f"{clean(t['speaker'])}: {clean(t['content'])}"
        spans.append((pos, pos + len(line)))
        lines.append(line)
        pos += len(line) + 1
    return "\n".join(lines), spans


def ranges(rel):
    out = []
    for a, b in rel:
        a, b = int(a), int(b)
        out.append((min(a, b), max(a, b)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-questions", type=int, default=2000)
    args = ap.parse_args()

    w = Writer("05_semantic", strategy="semantic", source="QMSum (train + val + test)",
               license="MIT", url="https://github.com/Yale-LILY/QMSum", scope="document",
               notes="One line per turn ('Speaker: content'), no topic headings. "
                     "meta.topics = gold topic segments as char offsets. Evidence = turns "
                     f"in the query's relevant span with >= {MIN_WORDS} words.")

    candidates = []
    for split in ("train", "val", "test"):
        path = download(BASE + f"{split}.jsonl", RAW / "05_semantic__qmsum_meetings" / f"{split}.jsonl")
        for i, line in enumerate(open(path, encoding="utf-8")):
            m = json.loads(line)
            doc_id = f"qmsum-{split}-{i:03d}"
            text, spans = render(m)
            n = len(spans)
            topics = []
            for t in m["topic_list"]:
                for a, b in ranges(t["relevant_text_span"]):
                    if a < n:
                        b = min(b, n - 1)
                        topics.append({"topic": t["topic"], "turns": [a, b],
                                       "start": spans[a][0], "end": spans[b][1]})
            w.add_doc(doc_id, text, title=doc_id, split=split, turns=n, topics=topics)

            for j, q in enumerate(m["specific_query_list"]):
                rs = [(a, min(b, n - 1)) for a, b in ranges(q["relevant_text_span"]) if a < n]
                ev, seen = [], set()
                for a, b in rs:
                    for k in range(a, b + 1):
                        if k in seen:
                            continue
                        seen.add(k)
                        s, e = spans[k]
                        turn = text[s:e]
                        content = turn.split(": ", 1)[-1]
                        if len(content.split()) >= MIN_WORDS:
                            ev.append(w.evidence(doc_id, turn, s))
                if not ev:
                    w.skip("no turn with >= 8 words in span")
                    continue
                candidates.append(dict(qid=f"qmsum-{split}-{i:03d}-{j:02d}",
                                       question=q["query"].strip(), answer=q["answer"].strip(),
                                       qtype="single" if len(rs) == 1 else "multi",
                                       evidence=ev, meeting=doc_id,
                                       turn_ranges=[list(r) for r in rs]))

    chosen = sample(candidates, args.max_questions, SEED)
    for q in chosen:
        w.add_question(q["qid"], q["question"], q["answer"], q["qtype"], q["evidence"],
                       meeting=q["meeting"], turn_ranges=q["turn_ranges"])
    w.prune_docs({q["meeting"] for q in chosen})
    w.write()


if __name__ == "__main__":
    main()
