# Reading results: the metrics, the retriever, k, and choosing a strategy

The leaderboard shows five metrics (recall, complete, MRR, precision, IoU) and two settings (retriever and k). This page explains:

- what each one measures and how to read it;
- how the numbers can mislead you;
- how to use them together to choose a chunking strategy for your documents.

For running evaluations and testing whether a difference is real, see [evaluation.md](evaluation.md).

## Contents

- [The leaderboard in one minute](#the-leaderboard-in-one-minute)
- [How a question is scored: a worked example](#how-a-question-is-scored-a-worked-example)
- [The metrics, one by one](#the-metrics-one-by-one)
- [The retriever](#the-retriever)
- [k](#k)
- [Choosing a strategy](#choosing-a-strategy)
- [Traps](#traps)

## The leaderboard in one minute

| Part | What it is |
|---|---|
| **Row** | A dataset. Each one is built to stress one strategy. |
| **Column** | A strategy. Implemented strategies come first; `whole_document` comes last because it is only a sanity check. |
| **Cell** | The completed run with the **highest recall** for that dataset and strategy, among the runs that match the Retriever and k filters. |
| **Metric toggle** | Shows another metric **of that same run**. Choosing Precision does not find the run with the best precision; it shows the precision of the best-recall run. |
| **Delta** (e.g. `+0.042`) | That cell minus the `fixed_size` cell in the same row: how much the strategy beats the baseline. |
| **Star** | The best value in the row. `whole_document` never gets a star, because it always wins recall. |
| **Target marker** | The strategy this dataset was built for. Its cell is the one that matters most in the row. |
| **"Cells mix …" warning** | The cells were measured with different retrievers or k values, so they can't be compared. Pick one retriever and one k. |

So the leaderboard is a **map of where you stand**, not a verdict. Two things it doesn't control:

1. **Chunk size.** Recall rises with chunk size, and the cell is the best-recall run. After a size sweep, the cell is usually the run with the largest chunks. Open the run and check `chunks.text_chars_mean` and `retrieved_chars` before you believe a win.
2. **Noise.** A cell is one run, with no confidence interval. Use the Compare page (paired bootstrap) before you call one strategy better than another.

## How a question is scored: a worked example

Everything is measured in **characters of the document**. A chunk counts by its **returned span**, which is the text the LLM would read. Overlapping returned spans are merged, so the same characters are never counted twice.

A document has 10,000 characters. The gold evidence is characters 900–1200 (300 characters). Fixed-size chunks of 500 characters, k = 3, and the retriever returns:

| Rank | Chunk span | Contains evidence? |
|---|---|---|
| 1 | 5000–5500 | no |
| 2 | 1000–1500 | 200 of the 300 evidence characters (1000–1200) |
| 3 | 1500–2000 | no |

| Metric | Calculation | Value |
|---|---|---|
| recall | evidence ∩ retrieved / evidence = 200 / 300 | **0.667** |
| precision | evidence ∩ retrieved / retrieved = 200 / 1500 | **0.133** |
| IoU | ∩ / ∪ = 200 / (300 + 1500 − 200) | **0.125** |
| hit | the evidence item is 67% covered, and 67% ≥ 50% | **yes** |
| complete | 67% < 90% | **no** |
| MRR | the first match is at rank 2 (200 ≥ half of min(300, 500)) → 1/2 | **0.5** |
| retrieved_chars | 5000–5500 + 1000–2000 merged | **1500** |

The chunk boundary at 1000 cut the evidence in half, and the chunk holding the first 100 characters (500–1000) wasn't retrieved. A strategy that cuts at sentence or paragraph boundaries, or adds overlap, would make this question **complete**. That is the kind of difference the datasets are built to expose.

On a run, each metric is the **mean over the answerable questions**. Unanswerable questions have no evidence and are left out.

## The metrics, one by one

### Recall: did we fetch the evidence?

`evidence ∩ retrieved / evidence`, from 0 to 1.

- **Read it as:** the share of the evidence the LLM would get to see. It's the main metric: if the evidence isn't retrieved, the model can't use it.
- **Raised for free by:** bigger chunks, a larger k, and wider returned spans (windows, parents). All three just read more text.
- **When it lies:**
  - in **document scope**, with k close to the number of chunks per document, you return nearly the whole document and recall approaches 1 for any strategy (saturation);
  - comparing a 1,500-character strategy with a 500-character one compares chunk sizes, not strategies.
- **Use it as the main metric** for single-span questions, and always together with `retrieved_chars`.

### Complete: did we find everything needed?

The share of questions where **every** evidence item is at least 90% covered.

- **Read it as:** the share of questions the LLM could answer fully. Recall gives credit for half the evidence; complete doesn't.
- **Why it matters:**
  - multi-hop questions need every span (09_proposition, 10_contextual);
  - long evidence is easily cut by a chunk boundary (04_document_structure, 08_hierarchical, the `boundary` question type).

  A strategy can raise recall from 0.40 to 0.45 by getting slightly more of each span, while complete doesn't move. Then it hasn't answered a single new question.
- **Expect** it to sit well below recall. A large gap between the two means evidence is being split or only some of the hops are found.
- **Use it as the main metric** for multi-span, multi-hop and boundary questions, and whenever the answer needs a whole table, clause or list.

### MRR: is the right chunk near the top?

The mean of `1 / rank` of the first chunk that matches an evidence item, and 0 if none of the top k matches. A chunk matches when the overlap is at least half of the smaller of the two spans.

- **Read it as:** 1.0 means the first chunk is right, 0.5 means it's usually second, 0.33 means third.
- **Why it matters:** many systems keep only the top 1–2 chunks, rerank, or show the first chunk as the "source". MRR tells you how well the ranking does without the help of a large k.
- **When it lies:** a large chunk that contains a small evidence span matches easily, so big chunks inflate MRR too. A larger k raises it only a little, because matches beyond rank k score 0 anyway.
- **Use it as the main metric** when your application keeps only 1–2 chunks. Use it as a tie-breaker when recall is equal: the strategy with the higher MRR needs a smaller k for the same recall.

### Precision: how much of what we fetched is useful?

`evidence ∩ retrieved / retrieved`, from 0 to 1.

- **Read it as:** the signal-to-noise ratio of the context. This is the cost side: tokens you pay for, and distractors that can confuse the LLM.
- **Expect** small numbers, usually 0.05–0.25. The evidence is often one sentence, while k chunks add up to thousands of characters. Precision can't go above `evidence length / retrieved_chars`.
- **Moves opposite to recall:** smaller chunks and a smaller k raise precision and lower recall.
- **Never optimise it alone.** Tiny chunks give high precision and useless recall.
- **Use it to decide between strategies that tie on recall:** the higher precision gives the same evidence in less context.

### IoU: recall and precision in one number

`∩ / ∪` (Jaccard similarity between the evidence and the retrieved text).

- **Read it as:** how tightly the retrieved text wraps the evidence. It is high only when you retrieve the evidence *and little else*.
- **Expect** small numbers, close to precision. Compare runs relative to each other, never against an absolute target.
- **Use it as a single summary** when you want "most evidence for the least text". It favours chunks about the size of the evidence. It is a good tie-breaker after recall, and a good guide when you sweep chunk size.

### On the run page, not on the leaderboard

| Metric | Use |
|---|---|
| **hit** | The share of questions where some evidence item is at least 50% covered. A lenient "found something". If hit is high and complete is low, evidence is being cut. |
| **retrieved_chars** | The mean number of merged characters returned per question: the context budget. Read it next to every recall number. |
| **chunks.text_chars_mean** | The actual chunk size. Compare strategies at similar values. |
| **chunks.per_doc** | In document scope, it must be well above k. |
| **by type** | Metrics per question type (`single`, `boundary`, `multi`, `context`, `coref`, `aggregate`). A strategy usually wins on one type, not on all of them. |

### Which metric answers which question

| You want to know… | Look at |
|---|---|
| Will the LLM see the evidence at all? | recall |
| Will the LLM see *all* of it, for multi-part answers? | complete (and hit to see whether it's partial) |
| Can I keep only 1–2 chunks? | MRR, and recall at k=1 or 2 |
| How much context am I paying for? | retrieved_chars, precision |
| Most evidence for the least text? | IoU |

## The retriever

The retriever ranks the chunks for each question, and k decides how many to return. A chunking strategy is always measured *through* a retriever, so the same strategy can rank differently with another retriever.

| Retriever | How it ranks | Good at | Weak at | Use it for |
|---|---|---|---|---|
| **bm25** | Okapi BM25 over words: rare words that appear in the question score high (stopwords are removed; length-normalised with k1 = 1.5, b = 0.75) | Exact names, numbers, identifiers, code symbols. Fast, no model. | Paraphrases ("revenue" vs "sales"); chunks that say "it" or "the company" instead of the name | **The default.** The baselines use it. It shows most clearly whether a chunk contains the question's words. |
| **dense** | Cosine similarity of local embeddings (bge-small) | Paraphrases and meaning | Long chunks blur into an average meaning; exact identifiers; slow to index large corpora on CPU | Checking whether a failure comes from vocabulary rather than chunking. Strategies whose point is meaning (semantic). |
| **random** | Random scores (seeded per question) | Nothing, on purpose | Everything | **The floor.** Its recall is about `k × chunk length / document length`. A real retriever must beat it by far. |

How the retriever and the chunking interact:

- **Strategies that add words help BM25 most:** contextual headers, heading paths (markdown_header) and propositions put the missing names into the chunk. On 10_contextual and 09_proposition, run BM25 first.
- **Smaller, focused chunks help dense:** a 2,000-character chunk is embedded as one average vector, so a single sentence inside it gets lost.
- **If dense beats BM25 by far for *every* strategy** on a dataset, you have a vocabulary problem, not a chunking problem. Chunking won't fix it.

Rules:

1. Compare strategies **within one retriever**. Set the leaderboard's Retriever filter, or you may be comparing BM25 cells with dense cells.
2. Choose the retriever your real application will use. If a strategy wins only with one retriever, say so in your conclusion.

## k

k is the number of chunks returned per question. In a real system, it decides how much context goes into the prompt.

| When k goes up… | Effect |
|---|---|
| recall, hit, complete | rise (more chances to cover the evidence) |
| precision, IoU | fall (more irrelevant text) |
| retrieved_chars | rises roughly in proportion: `k × returned chunk size` |
| MRR | rises a little at most: a match beyond the old k now counts |

### Scope and saturation

Each dataset has a scope:

- **corpus** (01, 02, 03, 06, 09, 10): the retriever searches every chunk of every document. k = 5 is far below the number of chunks, so recall can move freely.
- **document** (04, 05, 07, 08): the retriever searches only the chunks of the question's own documents. If k is close to `chunks.per_doc`, you return almost the whole document, and recall is high for any strategy.

| Dataset | Scope | Chunks per doc (fixed-size 500) | Safe k |
|---|---|---|---|
| 04_document_structure | document | 56 | 5 |
| 05_semantic | document | 114 | 5 |
| 07_tabular | document | 4.4 | **1–2** (at k = 5, recall is 0.971 for the baseline: saturated) |
| 08_hierarchical | document | 153 | 5 |

Strategies with bigger chunks make fewer chunks per document. Check `chunks.per_doc` on each run, not only the baseline's. The "Is this result OK?" card on the run page warns about saturation.

### Choosing k

- **Use the k your application would use.** If the prompt holds about 2,500 characters of context, that's k = 5 with 500-character chunks, or k = 2 with 1,200-character chunks.
- **Compare at an equal budget, not an equal k,** when strategies produce different chunk sizes. Parent-child returns parents, so at the same k it reads much more. Compare it at a lower k, or compare recall against `retrieved_chars`.
- **k = 5** is the standard here; the baselines use it. Use **k = 1–2** for 07_tabular, and to test ranking quality (it is close to an MRR test).

## Choosing a strategy

### 1. Describe your documents and questions

| If your documents and questions look like… | Strategy to try | Its dataset | Main metric |
|---|---|---|---|
| Plain prose, short factual questions | fixed_size, recursive | 01, 02 | recall |
| Prose where cuts mid-sentence hurt | recursive, sentence | 02, 03 | complete, `boundary` type |
| Markdown or HTML with headings; answers inside a section | markdown_header | 04 | complete, recall |
| Long transcripts where the topic drifts, no headings | semantic | 05 | recall, IoU |
| Source code; questions about functions or classes | code_ast | 06 | recall, MRR |
| Tables mixed with text; answers need whole rows or tables | table | 07 (k = 1–2) | complete, `aggregate` type |
| Long nested documents (contracts); a small match needs its surrounding clause | parent_child | 08 | complete, recall at equal retrieved_chars |
| Dense facts; questions phrased unlike the text; multi-hop | proposition | 09 | complete |
| Chunks that don't name their subject ("the company", "it") | contextual | 10 | recall, complete with BM25 |

### 2. Fix the setup

Use the same dataset, seed (13), number of questions (300), retriever and k for every run you will compare. The leaderboard filters should then show no "Cells mix" warning.

### 3. Run the baseline, then the candidate

Start with `fixed_size` 500/50. It's already on the leaderboard for every large dataset. Then run your strategy on its target dataset.

### 4. Sweep size, then compare at equal size and budget

Run each strategy at 2–3 sizes (`make sweep`). Then:

- pair runs with a similar `chunks.text_chars_mean`, or a similar `retrieved_chars`;
- or, better, plot recall against `retrieved_chars` for both strategies. The better strategy's curve is higher: more evidence for the same amount of text.

### 5. Decide with the paired test

On the Compare page:

- **B is better** when the 95% CI of B − A for your main metric is entirely above 0.
- If the CI includes 0, the strategies are **equivalent on this data**. That's a valid result.

### 6. Break ties and check the cost

| Situation | Choose |
|---|---|
| B wins recall by reading much more text (higher retrieved_chars) | Not a win yet. Compare at equal budget. |
| Equal recall; B has higher precision or IoU | B: same evidence, less context. |
| Equal recall; B has higher MRR | B: you can lower k. |
| B wins recall but not complete, on a multi-hop dataset | Not a real win: no new questions answered. |
| Equivalent results | The simpler and cheaper strategy. |

The cost side matters too:

- fixed_size, recursive and sentence are free and instant;
- semantic needs embeddings when you index;
- proposition and contextual call an LLM for every document, which costs money and time.

A strategy that is only slightly better must earn that cost.

### 7. Read the failures

Open the worst questions (sort by recall, ascending) and name the failure type: evidence cut in half, right section but wrong chunk, missing words, or a vocabulary mismatch. The table in [evaluation.md, step 5](evaluation.md#step-5-read-the-failures) maps each failure type to a fix. If you can't say *why* a strategy wins, you don't know whether the win will carry over to your own documents.

### A worked reading

The baselines (fixed-size 500/50, BM25, k = 5) from [evaluation.md](evaluation.md#step-2-compare-against-the-baselines):

- **07_tabular: recall 0.971, complete 0.953.** It looks solved, but this is saturation: about 4.4 chunks per document and k = 5. Rerun at k = 1 before comparing a table strategy.
- **10_contextual: recall 0.357, complete 0.073.** The gap between the two shows that one of the hops is usually missing. Judge contextual by **complete**: a gain in recall alone means partial evidence, not answered questions.
- **05_semantic: precision 0.241** is high for this project, because the evidence spans are long. A semantic strategy should keep precision while raising recall. A recall gain from bigger chunks would lower precision.
- **01_fixed_size: recall 0.865.** Fixed-size already does well on short SQuAD-style evidence. That's the point of this dataset: not every corpus needs a clever chunker.

## Traps

- **Reading a cell without opening the run.** The cell is the best-recall run, often the one with the largest chunks. Check the chunk size and `retrieved_chars`.
- **Mixed retriever or k.** The leaderboard warns about it. Set both filters.
- **Saturation in document scope.** k must stay well below `chunks.per_doc` (07_tabular at k = 5).
- **Recall without budget.** Parent-child and sentence windows return more text; compare at equal `retrieved_chars`.
- **Precision alone.** Tiny chunks win precision and lose everything else.
- **Overlapping CIs read as a win.** A 0.02 difference over 300 questions is usually noise. Use the paired test.
- **One dataset, one conclusion.** A strategy that wins on its target dataset may lose elsewhere. The leaderboard's rows show where it generalises.
