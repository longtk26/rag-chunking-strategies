# Raw downloads

The original benchmark files, as published, before conversion. Each folder is named `<NN>_<strategy>__<source>_<content>`, so it sorts next to the dataset it feeds (`datasets/large/<NN>_<strategy>/`) and the converter that reads it (`scripts/prepare/<NN>_<strategy>.py`).

The converters download a file only when it's missing, so you can delete a folder to fetch it again. This folder is gitignored.

| Folder | What's inside | Main files | License |
|---|---|---|---|
| `01_fixed_size__squad_v2_wikipedia` | SQuAD v2 dev: 35 Wikipedia articles, questions with answer spans, plus unanswerable ones | `validation.parquet` | CC BY-SA 4.0 |
| `02_recursive__chroma_chunking_eval` | Chroma's chunking benchmark: 5 mixed corpora (speech, Wikipedia, chat logs, finance, PubMed) with reference excerpts | `corpora/*.md`, `questions_df.csv` | MIT |
| `03_sentence__scifact_claims` | SciFact: 5,183 scientific abstracts, claims with rationale sentences | `data/corpus.jsonl`, `data/claims_*.jsonl` | CC BY-NC 2.0 |
| `04_document_structure__qasper_papers` | Qasper: full-text NLP papers with sections, questions with evidence paragraphs | `qasper-{train,dev}-v0.3.json` | CC BY 4.0 |
| `05_semantic__qmsum_meetings` | QMSum: meeting transcripts with topic segments and queries over turn ranges | `{train,val,test}.jsonl` | MIT |
| `06_code__repoqa_repos` | RepoQA: 60 repos in 5 languages, with descriptions of 10 "needle" functions each | `repoqa-2024-06-23.json` | Apache-2.0 (code: each repo's license) |
| `07_tabular__tatqa_financial_tables` | TAT-QA: tables and paragraphs from annual reports, with questions including arithmetic | `tatqa_dataset_{train,dev}.json` | MIT |
| `08_hierarchical__cuad_contracts` | CUAD v1: 510 commercial contracts with clauses annotated in 41 categories | `CUADv1.json` | CC BY 4.0 |
| `09_proposition__hotpotqa_wikipedia` | HotpotQA distractor dev: multi-hop questions over Wikipedia intros, with supporting sentences | `distractor_validation.parquet` | CC BY-SA 4.0 |
| `10_contextual__multihoprag_news` | MultiHop-RAG: 609 news articles (2023) and multi-hop queries with evidence facts | `corpus.json`, `MultiHopRAG.json` | ODC-BY |
