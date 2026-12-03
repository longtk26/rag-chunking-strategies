"""Qasper -> datasets/large/04_document_structure (document-structure chunking).

NLP papers rendered as Markdown with a real heading hierarchy ("Parent :::
Child" section names become ## / ### headings). Questions were written by
people who read only the title and abstract, so they often say "they" / "the
paper": retrieval is scoped to the question's own paper.

Evidence = the paper paragraphs annotators marked (figure/table evidence is
dropped). One question per Qasper question, using its first answer.

Source: https://allenai.org/data/qasper  (CC BY 4.0)
"""

import argparse
import json
import re
import tarfile

from common import RAW, SEED, Writer, download, sample

URL = "https://qasper-dataset.s3.us-west-2.amazonaws.com/qasper-train-dev-v0.3.tgz"
UNANSWERABLE_SHARE = 0.15


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def render(paper):
    """Markdown text and {paragraph text: offset} for the first occurrence."""
    parts, offsets, pos = [], {}, 0
    emitted = set()

    def add(block, para=False):
        nonlocal pos
        if parts:
            parts.append("\n\n")
            pos += 2
        if para and block not in offsets:
            offsets[block] = pos
        parts.append(block)
        pos += len(block)

    add("# " + clean(paper["title"]))
    add("## Abstract")
    abstract = clean(paper["abstract"])
    if abstract:
        add(abstract, para=True)
    for sec in paper["full_text"]:
        names = [clean(n) for n in (sec.get("section_name") or "").split(":::") if clean(n)]
        for depth in range(len(names)):
            path = tuple(names[: depth + 1])
            if path not in emitted:
                emitted.add(path)
                add("#" * min(depth + 2, 6) + " " + names[depth])
        for p in sec["paragraphs"]:
            p = clean(p)
            if p:
                add(p, para=True)
    return "".join(parts), offsets


def answer_text(a):
    if a["yes_no"] is not None:
        return "Yes" if a["yes_no"] else "No"
    if a["free_form_answer"]:
        return a["free_form_answer"].strip()
    if a["extractive_spans"]:
        return "; ".join(s.strip() for s in a["extractive_spans"])
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-questions", type=int, default=2000)
    args = ap.parse_args()

    raw = RAW / "04_document_structure__qasper_papers"
    tgz = download(URL, raw / "qasper-train-dev-v0.3.tgz")
    if not (raw / "qasper-dev-v0.3.json").exists():
        with tarfile.open(tgz) as t:
            t.extractall(raw, filter="data")

    w = Writer("04_document_structure", strategy="document_structure",
               source="Qasper v0.3 (dev, then train)", license="CC BY 4.0",
               url="https://allenai.org/data/qasper", scope="document",
               notes="Papers as Markdown with ## / ### headings from Qasper section names. "
                     "Evidence = annotator-marked paragraphs (first answer only); "
                     "figure/table evidence dropped. Unanswerable capped at ~15%.")

    answerable, unanswerable = [], []
    for split in ("dev", "train"):
        papers = json.load(open(raw / f"qasper-{split}-v0.3.json"))
        for pid, paper in papers.items():
            text, offsets = render(paper)
            w.add_doc(pid, text, title=clean(paper["title"]), split=split)
            for qa in paper["qas"]:
                if not qa["answers"]:
                    w.skip("no answers")
                    continue
                a = qa["answers"][0]["answer"]
                base = dict(qid=f"qasper-{qa['question_id'][:12]}", question=clean(qa["question"]),
                            paper=pid, split=split)
                if a["unanswerable"]:
                    unanswerable.append((split, dict(base, answer="Unanswerable from the paper.",
                                                     qtype="unanswerable", evidence=[])))
                    continue
                ans = answer_text(a)
                if not ans:
                    w.skip("empty answer")
                    continue
                ev, seen = [], set()
                for para in a["evidence"]:
                    para = clean(para)
                    if not para or para.startswith("FLOAT SELECTED") or para in seen:
                        continue
                    seen.add(para)
                    if para in offsets:
                        ev.append(w.evidence(pid, para, offsets[para]))
                    else:
                        w.skip("evidence item is a section heading, dropped")
                if not ev:
                    w.skip("no text evidence (figure/table only or missing)")
                    continue
                answerable.append((split, dict(base, answer=ans,
                                               qtype="single" if len(ev) == 1 else "multi",
                                               evidence=ev)))

    # dev first, then train
    n_un = int(args.max_questions * UNANSWERABLE_SHARE)
    n_ans = args.max_questions - n_un

    def take(items, n):
        dev = [q for s, q in items if s == "dev"]
        train = [q for s, q in items if s == "train"]
        return dev[:n] if len(dev) >= n else dev + sample(train, n - len(dev), SEED)

    chosen = take(answerable, n_ans) + take(unanswerable, n_un)
    for q in chosen:
        w.add_question(q["qid"], q["question"], q["answer"], q["qtype"], q["evidence"],
                       paper=q["paper"], split=q["split"])
    w.prune_docs({q["paper"] for q in chosen})
    w.write()


if __name__ == "__main__":
    main()
