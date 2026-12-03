# Evaluation: how to run it and how to know a result is OK

For what each metric, the retriever and k mean, and how to choose a strategy from the results, see [reading-results.md](reading-results.md).

## What a run does

```
dataset ──► sample N questions (seed) ──► chunk the documents ──► check the contract
   │                                                                   │
   │            scope=document: only the questions' own documents      ▼
   └──────────► scope=corpus:   every document              index chunk.text (BM25 / dense)
                                                                       │
     for each question: top-k chunks (identical returned spans count once) ──► score vs gold evidence
                                                                       │
                                     aggregate (+ 95% bootstrap CI), by question type, chunk stats
```

Everything is measured in **characters of the document**. Gold evidence is a list of spans (`doc`, `start`, `text`). A retrieved chunk counts by its **returned span**: what the LLM would read. For parent-child that's the parent; for sentence-window, the window.

## Running

```bash
cd be
make sanity                                   # 1. trust the evaluator (see below), ~5 s
make eval  D=large/02_recursive S=fixed_size P='size=800 overlap=100'            # one run
make eval  D=large/02_recursive S=fixed_size P='size=800 overlap=100' R=dense K=3 N=500
make sweep D=large/02_recursive S=fixed_size G='size=200,500,1000 overlap=0,100'   # a grid
.venv/bin/python -m scripts.eval list         # recent runs
```

`D`/`S`/`P`/`R`/`K`/`N` = dataset / strategy / params / retriever (`bm25`, `dense`, `random`) / k / max questions. Runs are saved to Postgres, so the UI shows them; add `--no-save` to only print. The UI's **New run** form calls the same code through `POST /api/v1/evaluations`.

## The metrics

| Metric | Formula | Question it answers | Watch out |
|---|---|---|---|
| **recall** | evidence ∩ retrieved / evidence | Did we fetch the evidence? | Bigger chunks or more k raise it for free |
| **precision** | evidence ∩ retrieved / retrieved | How much of what we fetched is useful? | Usually 0.05–0.25; it's the cost side |
| **iou** | ∩ / ∪ | Both at once | Small numbers; compare relative to each other |
| **hit** | some evidence item ≥ 50% covered | Did we find anything useful? | Lenient |
| **complete** | every evidence item ≥ 90% covered | Did we find *everything* needed? | Strict; the best single signal for multi-hop |
| **mrr** | 1 / rank of the first matching chunk | Is the right chunk near the top? | Matters when you'll only keep 1–2 chunks |
| **retrieved_chars** | merged characters returned per question | Context budget the LLM would pay | Compare strategies at similar budgets |

Unanswerable questions get no retrieval metrics; they're counted in `counts.unanswerable`. Every aggregate has a `_ci`: a 95% confidence interval from resampling the questions.

## Step 1: trust the evaluator before trusting a number

`make sanity` runs 5 checks. All must pass:

| Check | Why it must hold | What a failure means |
|---|---|---|
| `whole_document` with document scope: recall@1 = 1.0 | The only chunk *is* the document, so it holds all evidence | The span or offset logic is broken |
| BM25 recall > 3× random recall | Any real retriever must beat chance by far | Retrieval or tokenisation is broken |
| Same config twice → identical metrics | Sampling and chunking are seeded and deterministic | Hidden randomness: results can't be compared |
| recall@1 ≤ recall@3 ≤ recall@10 | More chunks can't cover less | Ranking or dedupe bug |
| size 2000 vs 200: precision drops | Big chunks carry more irrelevant text | Precision is computed wrongly |

Also run `make test`: unit tests for every metric, plus the contract tests for each strategy you've implemented.

## Step 2: compare against the baselines

Fixed-size 500/50, BM25, k=5, 300 questions (seed 13), measured on 2026-12-03 (run ids 3–12):

| Dataset | Scope | Chunks/doc | Recall [95% CI] | Precision | Complete |
|---|---|---|---|---|---|
| 01_fixed_size | corpus | 62 | 0.865 [0.829–0.903] | 0.065 | 0.799 |
| 02_recursive | corpus | 644 | 0.768 [0.730–0.809] | 0.080 | 0.647 |
| 03_sentence | corpus | 3.5 | 0.599 [0.549–0.649] | 0.096 | 0.470 |
| 04_document_structure | document | 56 | 0.316 [0.276–0.354] | 0.111 | 0.112 |
| 05_semantic | document | 114 | 0.264 [0.236–0.295] | 0.241 | 0.020 |
| 06_code | corpus | 14 | 0.259 [0.213–0.305] | 0.051 | 0.167 |
| 07_tabular | document | 4.4 | 0.971 [0.954–0.987] | 0.149 | 0.953 |
| 08_hierarchical | document | 153 | 0.409 [0.361–0.457] | 0.105 | 0.241 |
| 09_proposition | corpus | 1.6 | 0.581 [0.545–0.617] | 0.118 | 0.300 |
| 10_contextual | corpus | 23 | 0.357 [0.319–0.399] | 0.059 | 0.073 |

A strategy built for a dataset should beat this baseline **on that dataset**, at a similar `retrieved_chars`.

**The saturation trap (07_tabular).** With document scope, k=5 and only about 4.4 chunks per document, the retriever returns almost the whole document, so recall is about 1 whatever the chunking. A metric that can't move can't tell strategies apart. Rule: **in document scope, keep k well below chunks per doc.** For 07, use `K=1` or `K=2`. `metrics.chunks.per_doc` is printed on every run.

## Step 3: is a difference real?

Questions vary a lot, so with 300 questions a recall difference of 0.02 is usually noise.

1. **Quick look: confidence intervals.** If two runs' 95% CIs don't overlap, the difference is very likely real. If they overlap, you don't know yet.
2. **The right test: a paired comparison.** Both runs answered the *same* questions (same dataset, seed and `max_questions`), so compare per question. Resampling question pairs removes most of the noise:
   - **UI:** the Compare page.
   - **API:** `GET /api/v1/evaluations/compare?ids=A,B`.

   For each metric it returns:
   - `mean_diff` (B − A);
   - `ci`, the 95% interval of the difference;
   - `p_better`, the share of resamples where B > A;
   - `wins`, `losses` and `ties`.

   **Call B better when the CI of the difference is entirely above 0** (equivalently, `p_better` ≥ 0.975).
3. **Still unclear?** Raise `N` (more questions → narrower intervals; about 4× the questions halves the interval), or accept that the strategies are equivalent on this data. That's a valid result too.

## Step 4: make the comparison fair

Change **one thing at a time**, and keep these equal:

- dataset, `seed` and `max_questions` (the same questions);
- `retriever` and `k`;
- **chunk size.** Compare at a similar `chunks.text_chars_mean`, not similar settings. For example, LangChain's recursive splitter at `chunk_size=800` makes 555-character chunks, while fixed-size makes 794. Recall rises with chunk size, so unequal sizes decide the result before the strategy does.
- **context budget.** If strategy B returns twice the characters (parent-child, big windows), its recall gain may just be "read more". Check `retrieved_chars`, or compare B at k=3 against A at k=6.

A good way to see the whole trade-off is to sweep size for both strategies and look at recall *against* `retrieved_chars`. The better strategy's curve sits above the other's.

## Step 5: read the failures

Numbers say *how much*; the questions say *why*.

- **By type.** `metrics.by_type` and the run page split metrics by question type:
  - `boundary` should improve with overlap or structure-aware cuts;
  - `multi` needs every span (watch `complete`);
  - `aggregate` (tables) is limited by retrieval itself.
- **Worst questions first.** In the run page, sort by recall ascending and open one. The detail view highlights the gold evidence and each retrieved chunk in the document. You'll usually see one of these four failures:

| Failure | Looks like | Strategy fix |
|---|---|---|
| Evidence cut in half | Hit but not complete; a chunk ends mid-evidence | Overlap, sentence/structure boundaries |
| Right section, wrong chunk | Retrieved chunk is near the evidence | Bigger context span (window, parent-child) |
| Chunk lacks the words of the question | Evidence never retrieved; it uses "it" or "the company" | Heading path, contextual headers, propositions |
| Vocabulary mismatch | Paraphrased question, BM25 misses | `R=dense` (a retrieval problem, not a chunking one) |

## Checklist: "this result is OK"

The UI automates part of this list. Each run page has an **Is this result OK?** card covering:

- saturation;
- chunk size against the request;
- interval width;
- recall against the fixed-size 500/50 baseline on the same questions;
- characters read.

The Compare page has a **Is it fair?** card. Start the UI with `make fe` in the repo root, at http://localhost:3100.

- [ ] `make sanity` passes and `make test` is green for the strategy.
- [ ] The run finished with no contract problems, and the chunk stats look sane (mean size close to what you asked for, no huge p95).
- [ ] It beats the random retriever by far, and you know where it stands against the fixed-size baseline.
- [ ] In document scope, `chunks.per_doc` is well above `k` (no saturation).
- [ ] The comparison holds dataset, seed, `max_questions`, retriever and k equal, and chunk size or `retrieved_chars` roughly equal.
- [ ] The paired comparison's 95% CI of the difference excludes 0, or you report the strategies as equivalent.
- [ ] You opened at least 5 of the worst questions and can name the failure type.
- [ ] Re-running the same config gives the same numbers.

## API reference (results)

| Endpoint | What |
|---|---|
| `POST /api/v1/evaluations` | Start a run (background); body = dataset, strategy, strategy_params, retriever, k, max_questions, seed, label |
| `GET /api/v1/evaluations?dataset=&strategy=&status=` | List runs |
| `GET /api/v1/evaluations/{id}` | One run with metrics and progress |
| `GET /api/v1/evaluations/{id}/questions?type=&outcome=&sort=` | Per-question results (`outcome`: hit, miss, partial, complete, unanswerable) |
| `GET /api/v1/evaluations/{id}/questions/{qid}` | One question with its documents, for highlighting |
| `GET /api/v1/evaluations/compare?ids=A,B` | Paired comparison |
| `GET /api/v1/evaluations/leaderboard?retriever=&k=` | Best run per dataset × strategy |
| `DELETE /api/v1/evaluations/{id}` | Delete a run |

Interactive docs: http://127.0.0.1:8000/docs while `make run` is up.
