"""CUAD v1 -> datasets/large/08_hierarchical (parent-child / hierarchical chunking).

510 commercial contracts (long, nested articles > sections > clauses) with
lawyer-annotated clause spans for 41 categories. CUAD's questions are one
template ("Highlight the parts (if any) of this contract related to X"), so
each category gets a natural question here; the category stays in meta.

Skipped categories: Document Name, Parties, Agreement Date, Effective Date.
Their answers are bare names or dates (median 16-25 chars), which match by
accident in unrelated chunks and test lookup, not chunking.

Spans shorter than 30 chars are widened to their enclosing sentence (if that
sentence is under 1,000 chars) so evidence is never a bare string.

Sampling: answerable questions are drawn round-robin across categories (rare
categories are kept whole) and shuffled within a category so contracts are
spread; about 15% of the questions are unanswerable (category absent from the
contract). scope = "document": every question says "this contract".
"""

import argparse
import json
import random
import zipfile

from common import RAW, SEED, Writer, download, sentence_at, short_id

URL = "https://github.com/TheAtticusProject/cuad/raw/main/data.zip"

SKIP = {"Document Name", "Parties", "Agreement Date", "Effective Date"}

QUESTIONS = {
    "Expiration Date": "When does the initial term of this contract expire?",
    "Renewal Term": "What is the renewal term after the initial term of this contract expires, including any automatic extensions?",
    "Notice Period To Terminate Renewal": "How much notice is required to stop this contract from renewing?",
    "Governing Law": "Which state's or country's law governs this contract?",
    "Most Favored Nation": "If a third party gets better terms, is the buyer under this contract entitled to those better terms?",
    "Non-Compete": "Does this contract restrict a party from competing with the other party or operating in a certain geography or business?",
    "Exclusivity": "Does this contract contain an exclusive dealing commitment, such as buying all requirements from one party or not selling to third parties?",
    "No-Solicit Of Customers": "Is a party restricted from soliciting the other party's customers or partners under this contract?",
    "Competitive Restriction Exception": "What exceptions or carve-outs does this contract make to its non-compete, exclusivity or no-solicit restrictions?",
    "No-Solicit Of Employees": "Is a party restricted from soliciting or hiring the other party's employees or contractors under this contract?",
    "Non-Disparagement": "Does this contract require a party not to disparage the other party?",
    "Termination For Convenience": "Can a party terminate this contract without cause, just by giving notice?",
    "Rofr/Rofo/Rofn": "Does this contract grant a right of first refusal, first offer or first negotiation?",
    "Change Of Control": "What happens under this contract if a party undergoes a change of control, such as a merger or sale of substantially all its assets?",
    "Anti-Assignment": "Is consent or notice required before this contract can be assigned to a third party?",
    "Revenue/Profit Sharing": "Is one party required to share revenue or profit with the other party under this contract?",
    "Price Restrictions": "Does this contract restrict a party's ability to raise or reduce prices?",
    "Minimum Commitment": "Is there a minimum order, minimum amount or minimum number of units a party must buy under this contract?",
    "Volume Restriction": "Is there a fee increase or consent requirement if a party's use exceeds a certain threshold under this contract?",
    "Ip Ownership Assignment": "Does intellectual property created by one party become the property of the other party under this contract?",
    "Joint Ip Ownership": "Does this contract provide for joint or shared ownership of intellectual property?",
    "License Grant": "What license does one party grant to the other under this contract?",
    "Non-Transferable License": "Does this contract limit a party's ability to transfer the license it is granted?",
    "Affiliate License-Licensor": "Does this contract include a license grant by the licensor's affiliates or covering their intellectual property?",
    "Affiliate License-Licensee": "Does the license in this contract extend to the licensee's affiliates?",
    "Unlimited/All-You-Can-Eat-License": "Does this contract grant an enterprise, unlimited or all-you-can-eat usage license?",
    "Irrevocable Or Perpetual License": "Does this contract contain a license grant that is irrevocable or perpetual?",
    "Source Code Escrow": "Is a party required to deposit source code into escrow under this contract, and when is it released?",
    "Post-Termination Services": "What obligations does a party have after this contract is terminated or expires?",
    "Audit Rights": "Does a party have the right to audit the other party's books, records or premises under this contract?",
    "Uncapped Liability": "Is any party's liability uncapped under this contract, for example for IP infringement or breach of confidentiality?",
    "Cap On Liability": "Is there a cap on liability under this contract, or a time limit for bringing claims?",
    "Liquidated Damages": "Does this contract provide for liquidated damages or a termination fee?",
    "Warranty Duration": "How long does the warranty last under this contract?",
    "Insurance": "What insurance must a party maintain under this contract?",
    "Covenant Not To Sue": "Is a party restricted from contesting the other party's intellectual property or bringing claims against it under this contract?",
    "Third Party Beneficiary": "Does this contract name a third party beneficiary who can enforce its terms?",
}

MIN_SPAN = 30
MAX_SENTENCE = 1000


def widen(text, start, span):
    """Widen a short span to its enclosing sentence, keeping exact offsets."""
    if len(span) >= MIN_SPAN:
        return start, span
    s, sent = sentence_at(text, start)
    if s <= start and start + len(span) <= s + len(sent) and len(sent) <= MAX_SENTENCE:
        return s, sent
    return start, span


def round_robin(groups, n, rng):
    """Pick up to n items, one per group per round, groups shuffled within."""
    pools = {k: rng.sample(v, len(v)) for k, v in sorted(groups.items())}
    picked = []
    while len(picked) < n and any(pools.values()):
        for k in sorted(pools):
            if pools[k] and len(picked) < n:
                picked.append(pools[k].pop())
    return picked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-questions", type=int, default=2000)
    ap.add_argument("--unanswerable-share", type=float, default=0.15)
    args = ap.parse_args()

    raw = RAW / "08_hierarchical__cuad_contracts"
    z = download(URL, raw / "data.zip")
    with zipfile.ZipFile(z) as zf:
        data = json.loads(zf.read("CUADv1.json"))["data"]

    w = Writer("08_hierarchical", strategy="hierarchical (parent-child, small-to-big)",
               source="CUAD v1 (Contract Understanding Atticus Dataset)", license="CC BY 4.0",
               url="https://www.atticusprojectai.org/cuad", scope="document",
               notes="Long contracts with nested articles/sections/clauses. Questions are "
                     "rewritten from CUAD's per-category template; evidence is the annotated "
                     "clause text. Skipped categories: " + ", ".join(sorted(SKIP)) + ".")

    answerable, impossible = {}, []
    for art in data:
        title = art["title"]
        assert len(art["paragraphs"]) == 1, title
        para = art["paragraphs"][0]
        text = para["context"]
        doc_id = w.add_doc(short_id(title), text, title=title)
        for qa in para["qas"]:
            cat = qa["id"].split("__")[-1]
            if cat in SKIP:
                continue
            if cat not in QUESTIONS:
                raise KeyError(f"no question for category {cat!r}")
            if qa["is_impossible"] or not qa["answers"]:
                impossible.append((doc_id, cat, qa["id"]))
                continue
            spans = {}
            for a in qa["answers"]:
                s, t = widen(text, a["answer_start"], a["text"])
                spans[(s, t)] = None
            # drop spans fully contained in another span of the same question
            spans = sorted(spans)
            kept = [(s, t) for s, t in spans
                    if not any(s2 <= s and s + len(t) <= s2 + len(t2) and (s2, t2) != (s, t)
                               for s2, t2 in spans)]
            answerable.setdefault(cat, []).append((doc_id, cat, qa["id"], kept))

    rng = random.Random(SEED)
    n_unans = round(args.max_questions * args.unanswerable_share)
    picked = round_robin(answerable, args.max_questions - n_unans, rng)
    picked_unans = rng.sample(impossible, min(n_unans, len(impossible)))

    rows = [(p[2], p) for p in picked] + [(u[2], u) for u in picked_unans]
    rows.sort(key=lambda r: short_id(r[0]))  # stable mixed order, not grouped by category
    for raw_id, row in rows:
        doc_id, cat = row[0], row[1]
        title = w.docs[doc_id]["title"]
        qid = "cuad-" + short_id(raw_id)
        if len(row) == 3:
            w.add_question(qid, QUESTIONS[cat], "Not stated in this contract.", "unanswerable", [],
                           category=cat, contract=title, doc=doc_id)
            continue
        ev = [w.evidence(doc_id, t, s) for s, t in row[3]]
        if any(e is None for e in ev):
            w.skip("offset mismatch")
            continue
        answer = " ... ".join(e["text"] for e in ev)
        w.add_question(qid, QUESTIONS[cat], answer, "single" if len(ev) == 1 else "multi", ev,
                       category=cat, contract=title, doc=doc_id)

    w.prune_docs({q["meta"]["doc"] for q in w.questions})
    w.write()


if __name__ == "__main__":
    main()
