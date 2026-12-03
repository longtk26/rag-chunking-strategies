"""Shared helpers for the dataset converters in scripts/prepare/.

Every converter downloads one public benchmark into data/raw/<source>/ and writes
one dataset folder, datasets/large/<NN_name>/, in the common format:

  corpus.jsonl     one document per line
                   {"id": str, "title": str, "text": str, "meta": {...}}
  questions.jsonl  one question per line
                   {"id": str, "question": str, "answer": str, "type": str,
                    "evidence": [{"doc": <doc id>, "start": int, "text": str}],
                    "meta": {...}}
  meta.json        name, strategy, source, license, url, scope, counts, notes

Evidence rules (checked by Writer.add_question and scripts/validate_datasets.py):
  - doc_text[start:start + len(text)] == text, exactly.
  - Evidence is a sentence, paragraph, row or function, never a bare answer
    string like "1066": short strings match by accident in unrelated chunks.
  - "unanswerable" questions have evidence == [].

scope (in meta.json) says where retrieval should search during evaluation:
  "corpus"    search every document (questions name what they are about)
  "document"  search only the question's own document (questions say "the
              paper", "this contract", "the meeting" and are ambiguous across
              the corpus; chunking is then measured inside one document)

Question types: see TYPES in scripts/validate_datasets.py.
"""

import hashlib
import json
import random
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
LARGE = ROOT / "datasets" / "large"

SEED = 13  # fixed seed so every run samples the same questions


def download(url, dest):
    """Download url to dest once; later runs reuse the file."""
    dest = Path(dest)
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"  downloading {url}", file=sys.stderr)
    req = urllib.request.Request(url, headers={"User-Agent": "rag-chunking-research/0.1"})
    with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
        while True:
            block = r.read(1 << 20)
            if not block:
                break
            f.write(block)
    tmp.rename(dest)
    return dest


def sample(items, n, seed=SEED):
    """Deterministic sample of at most n items, keeping the original order."""
    items = list(items)
    if n is None or len(items) <= n:
        return items
    idx = sorted(random.Random(seed).sample(range(len(items)), n))
    return [items[i] for i in idx]


def short_id(*parts, n=10):
    return hashlib.sha1("\x1f".join(map(str, parts)).encode()).hexdigest()[:n]


_SENT_END = re.compile(r"(?<=[.!?])[\"')\]]*\s+(?=[\"'(\[]?[A-Z0-9])")


def sentence_bounds(text):
    """Rough sentence splitter: list of (start, end) offsets. Good enough to pick
    the sentence around an answer; not meant to be a chunking strategy."""
    bounds, start = [], 0
    for m in _SENT_END.finditer(text):
        # keep closing quotes/brackets with the sentence, drop the whitespace
        end = m.start() + len(m.group(0).rstrip())
        bounds.append((start, end))
        start = m.end()
    bounds.append((start, len(text)))
    merged = []
    for s, e in bounds:
        if merged and _ABBREV.search(text[merged[-1][0]:merged[-1][1]]):
            merged[-1] = (merged[-1][0], e)  # "Dr." / "U.S." / "J." didn't end a sentence
        else:
            merged.append((s, e))
    return [(s, e) for s, e in merged if text[s:e].strip()]


_ABBREV = re.compile(
    r"(?:\b(?:Mr|Mrs|Ms|Dr|Prof|Sr|Jr|St|Mt|vs|etc|e\.g|i\.e|Inc|Ltd|Co|Corp|No|Fig|Eq|"
    r"Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec|al)\.|\b[A-Z]\.|\b(?:[A-Z]\.){2,})$"
)


def sentence_at(text, offset):
    """(start, sentence) of the sentence containing char offset, or of the
    sentence just before it if offset falls in the gap between two."""
    prev = None
    for s, e in sentence_bounds(text):
        if s <= offset < e:
            return s, text[s:e]
        if s > offset:
            break
        prev = (s, e)
    if prev:
        return prev[0], text[prev[0]:prev[1]]
    return 0, text


def norm_ws(s):
    return re.sub(r"\s+", " ", s).strip()


class Writer:
    """Collects documents and questions, checks evidence, writes the folder."""

    def __init__(self, name, *, strategy, source, license, url, scope, notes=""):
        self.name = name
        self.dir = LARGE / name
        self.meta = dict(name=name, strategy=strategy, source=source, license=license,
                         url=url, scope=scope, notes=notes)
        self.docs = {}
        self.questions = []
        self.skipped = {}

    def add_doc(self, doc_id, text, title="", **meta):
        if doc_id in self.docs:
            if self.docs[doc_id]["text"] != text:
                raise ValueError(f"doc {doc_id} added twice with different text")
            return doc_id
        self.docs[doc_id] = {"id": doc_id, "title": title, "text": text, "meta": meta}
        return doc_id

    def evidence(self, doc_id, text, start=None):
        """Build an evidence item; finds start if not given. Returns None if the
        text is not in the document (caller decides whether to skip)."""
        doc = self.docs[doc_id]["text"]
        if start is None:
            start = doc.find(text)
            if start < 0:
                return None
        if doc[start:start + len(text)] != text:
            return None
        return {"doc": doc_id, "start": start, "text": text}

    def skip(self, reason):
        self.skipped[reason] = self.skipped.get(reason, 0) + 1

    def add_question(self, qid, question, answer, qtype, evidence, **meta):
        for e in evidence:
            doc = self.docs[e["doc"]]["text"]
            if doc[e["start"]:e["start"] + len(e["text"])] != e["text"]:
                raise ValueError(f"{qid}: evidence offset mismatch")
        if (qtype == "unanswerable") != (not evidence):
            raise ValueError(f"{qid}: type {qtype} with {len(evidence)} evidence items")
        self.questions.append({"id": qid, "question": question, "answer": answer,
                               "type": qtype, "evidence": evidence, "meta": meta})

    def prune_docs(self, keep_ids):
        """Drop documents not in keep_ids (e.g. after sampling questions)."""
        self.docs = {k: v for k, v in self.docs.items() if k in keep_ids}

    def write(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        used = {e["doc"] for q in self.questions for e in q["evidence"]}
        missing = used - set(self.docs)
        if missing:
            raise ValueError(f"evidence points at {len(missing)} missing docs")
        with open(self.dir / "corpus.jsonl", "w", encoding="utf-8") as f:
            for d in self.docs.values():
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
        with open(self.dir / "questions.jsonl", "w", encoding="utf-8") as f:
            for q in self.questions:
                f.write(json.dumps(q, ensure_ascii=False) + "\n")
        types = {}
        for q in self.questions:
            types[q["type"]] = types.get(q["type"], 0) + 1
        self.meta.update(
            docs=len(self.docs),
            chars=sum(len(d["text"]) for d in self.docs.values()),
            questions=len(self.questions),
            question_types=types,
            skipped=self.skipped,
        )
        (self.dir / "meta.json").write_text(json.dumps(self.meta, indent=2) + "\n")
        print(f"{self.name}: {len(self.docs)} docs, {self.meta['chars']:,} chars, "
              f"{len(self.questions)} questions {types}; skipped {self.skipped}")
