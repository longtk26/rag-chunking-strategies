# RAG chunking strategies

A place to learn RAG chunking strategies and measure how well each one works. Each strategy gets its own dataset, built from a public benchmark whose documents give that strategy something real to work with. Every question comes with gold evidence located by character offset, so any chunker can be scored the same way: do the retrieved chunks contain the evidence?

## Quick start

```bash
make data       # download the benchmarks and build datasets/large (a few minutes, about 500 MB on disk)
make validate   # check every dataset: evidence found at its offset, ids unique, types valid
make data MAX=500   # a smaller sample per dataset, for faster experiments
```

Requires [uv](https://docs.astral.sh/uv/). The converters run on Python 3.12 or later through `uv run`; the validator runs on any Python 3.9 or later.

## Run the lab

```bash
make be-install && make be   # API on http://127.0.0.1:8000 (Postgres on :5434), reloads when you save a strategy
make fe-install && make fe   # results UI on http://localhost:3100 (second terminal)
```

| Read | For |
|---|---|
| [docs/chunking-guide.md](docs/chunking-guide.md) | The strategy pattern, the chunk contract, and how to build each strategy with LangChain |
| [docs/evaluation.md](docs/evaluation.md) | Running evaluations (`make sanity`, `make eval`, `make sweep` in `be/`) and how to tell a result is OK |
| [docs/reading-results.md](docs/reading-results.md) | What each leaderboard metric, the retriever and k mean, and how to choose a strategy from them |
| [fe/README.md](fe/README.md) | What each page of the UI shows |

## Datasets

| # | Strategy | Source | What makes it a good test | Scope | Docs | Chars | Questions |
|---|---|---|---|---|---|---|---|
| 01 | Fixed-size | SQuAD v2 dev, articles flattened to one line | No paragraph breaks at all: only size and overlap matter | corpus | 35 | 0.97M | 2,000 |
| 02 | Recursive | Chroma chunking benchmark | Mixed prose with real paragraph and line breaks; built for chunking evaluation | corpus | 5 | 1.4M | 472 |
| 03 | Sentence / sentence-window | SciFact | Gold evidence is whole sentences from dense abstracts | corpus | 5,183 | 7.3M | 815 |
| 04 | Document structure (Markdown headers) | Qasper | Full papers rendered with `#`/`##`/`###`; evidence is paragraphs inside sections | document | 925 | 23.3M | 2,000 |
| 05 | Semantic | QMSum | Long meeting transcripts that drift between topics with no headings; gold topic segments in `meta` | document | 232 | 11.5M | 1,575 |
| 06 | Code (AST) | RepoQA | Find a function from its description among all files of 60 repos in 5 languages | corpus | 8,775 | 55.1M | 600 |
| 07 | Tabular | TAT-QA | Markdown tables plus paragraphs; evidence is table rows and paragraphs | document | 1,419 | 2.6M | 1,985 |
| 08 | Hierarchical (parent-child) | CUAD | Long contracts with nested sections; clauses that only make sense with their parent | document | 475 | 26.4M | 2,000 |
| 09 | Proposition | HotpotQA | Wikipedia intros full of "he" and "it": a sentence alone loses its entity | corpus | 19,210 | 10.4M | 2,000 |
| 10 | Contextual (chunk + document context) | MultiHop-RAG | News articles where a chunk needs its source and date to be found | corpus | 609 | 6.3M | 2,000 |

Some datasets have fewer than 2,000 questions because that's all their source provides: 02 (472), 03 (815), 05 (1,575) and 06 (600). 10 has 2,556 queries in total; use `--max-questions 2556` to keep them all.

Every strategy can and should be run on every dataset. The match above shows where a strategy is expected to shine, not the only place to test it.

**Scope** says where retrieval searches during evaluation:
- `corpus`: all documents.
- `document`: only the question's own document. Use it when questions say "the paper", "this contract" or "the meeting", which are ambiguous across the corpus.

A small hand-written set in `datasets/toy/01_fixed_size/` (1 document, 14 questions) is there to read by eye and smoke-test a chunker.

## Format

Each `datasets/large/<NN>_<strategy>/` has three files:

```
corpus.jsonl     {"id", "title", "text", "meta"}                    one document per line
questions.jsonl  {"id", "question", "answer", "type",
                  "evidence": [{"doc", "start", "text"}], "meta"}   one question per line
meta.json        source, license, url, scope, counts, what was skipped and why
```

`text[start:start + len(evidence.text)] == evidence.text` always holds. Evidence is a sentence, paragraph, table row, clause or function, never a bare answer like "1066".

Question types:

| Type | What it tests |
|---|---|
| `single` | One span answers it |
| `boundary` | A span over 200 characters that naive splitting tends to cut |
| `multi` | Several spans, often far apart |
| `aggregate` | Arithmetic over table cells |
| `unanswerable` | Not in the corpus: the system should say so |

## Layout

| Path | What |
|---|---|
| `scripts/prepare/common.py` | The shared writer, offset checks, downloads and seeded sampling |
| `scripts/prepare/NN_*.py` | One converter per dataset |
| `scripts/validate_datasets.py` | The dataset checker |
| `data/raw/` | The original downloads, one folder per dataset, listed in [data/raw/README.md](data/raw/README.md) (gitignored) |
| `datasets/large/` | The generated datasets (gitignored; rebuild with `make data`) |
| `datasets/toy/` | Hand-written datasets (committed) |
| `be/` | FastAPI backend: chunking strategies (the ones you implement), retrievers, the evaluator, saved runs |
| `fe/` | Next.js results UI: leaderboard, runs, question drill-down, paired comparison, chunk playground |
| `docs/` | The chunking guide and the evaluation guide |

Licenses follow the sources (see `data/raw/README.md`). SciFact is CC BY-NC, so it's for non-commercial research only.
