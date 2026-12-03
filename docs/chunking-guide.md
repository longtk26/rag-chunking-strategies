# Chunking guide: implement each strategy with LangChain

You implement 9 chunking strategies with LangChain. They're the stubs in `be/src/modules/chunking/infrastructure/strategies/`.

Each section explains:
- **how the strategy works**: the mechanism, which is what you're here to learn;
- **how to build it with LangChain**: which classes to use and how they plug into our interface;
- **what LangChain does inside**, and what it doesn't do for you;
- the traps, and which settings to sweep.

Two files are finished; read them first:
- `fixed_size.py`: the baseline, written without a framework. It shows the bare mechanism (slide a window, keep exact offsets) that every LangChain splitter builds on. The sanity checks and baseline numbers use it.
- `langchain_adapter.py` (in `chunking/infrastructure/`): how LangChain output becomes our chunks.

The code sketches are deliberately incomplete. You finish them: handling edge cases, keeping offsets exact, and passing the contract tests.

## Contents

1. [Why the strategy pattern](#why-the-strategy-pattern)
2. [The interface you implement](#the-interface-you-implement)
3. [The LangChain adapter](#the-langchain-adapter)
4. [Your workflow for each strategy](#your-workflow-for-each-strategy)
5. Strategies:
   - [recursive](#recursive)
   - [sentence](#sentence)
   - [markdown-header](#markdown-header)
   - [semantic](#semantic)
   - [code-ast](#code-ast)
   - [table](#table)
   - [parent-child](#parent-child)
   - [proposition](#proposition)
   - [contextual](#contextual)

---

## Why the strategy pattern

**Yes, it fits.** The strategy pattern is for a family of algorithms that:
- do the same job;
- can replace one another;
- get picked at run time.

Chunking matches all three. Every chunker turns a document into chunks. The evaluation, the preview endpoint and the UI don't care which algorithm ran. And you choose one by name and settings (`"recursive", {"chunk_size": 800}`).

```
           ┌──────────────────────────┐
 Context   │ Evaluator / Preview      │  calls strategy.chunk(doc), knows nothing else
           └────────────┬─────────────┘
                        │ IChunkingStrategy
       ┌────────────────┼──────────────────────┬──────────── ...
 FixedSizeStrategy  RecursiveStrategy  SemanticStrategy(embedder)  PropositionStrategy(llm)
                    └── wraps LangChain's RecursiveCharacterTextSplitter (an adapter inside a strategy)
```

What the pattern buys you here:
- **Adding a strategy touches one file**, plus a line in `_load_all.py`. The evaluator, API and UI pick it up through the registry.
- **Settings are typed and self-describing.** Each strategy has a Pydantic `Params` class. Bad values are rejected with a 400 error before anything runs. The UI builds its settings form from the class's JSON schema.
- **Dependencies are injected.** Semantic chunking needs an embedder and proposition chunking needs an LLM. They receive them through `self.deps`, which the tests replace with offline fakes.
- **LangChain stays an implementation detail.** Each strategy uses LangChain inside `chunk()`; nothing outside the strategy imports it. You could swap LangChain for another library, or your own code, one strategy at a time.

**Where a plain strategy pattern falls short, and how we handle it.** Not every strategy is "text in, verbatim slices out". The `ChunkEntity` has three parts so one interface fits all of them:

| Strategy | Searched text (`text`) | Span it came from (`start, end`) | Span the LLM reads (`context_start, context_end`) |
|---|---|---|---|
| fixed, recursive, sentence, semantic, code | the slice itself | the slice | same as the slice |
| sentence-window | one sentence | that sentence | the sentence ± N neighbours |
| parent-child | a small child | the child | the parent section |
| markdown / table / contextual | header + slice | the slice | same as the slice |
| proposition | a rewritten fact | its source paragraph | the paragraph |

The evaluation always scores the **context span**, because that is what an LLM would actually read.

## The interface you implement

From `be/src/modules/chunking/ports/output/chunking_strategy.py`:

```python
class IChunkingStrategy(ABC):
    name: ClassVar[str]                  # registry key
    title: ClassVar[str]
    summary: ClassVar[str]
    target_dataset: ClassVar[str]
    Params: ClassVar[type[StrategyParams]]
    rewrites_text: ClassVar[bool] = False   # set True if text != doc.text[start:end]
    min_coverage: ClassVar[float] = 0.95    # share of the document that must sit in some chunk

    def __init__(self, params, deps): ...   # self.params, self.deps.embedder, self.deps.llm

    @abstractmethod
    def chunk(self, doc: DocumentEntity) -> list[ChunkEntity]: ...

    def chunk_many(self, docs): ...          # override to batch work across documents

    @staticmethod
    def make_chunk(doc, index, start, end, **kwargs) -> ChunkEntity
        # text defaults to doc.text[start:end]
        # kwargs: text=..., context_start=..., context_end=..., meta={...}
```

**The contract** (checked by `validate_chunks()`, the contract tests and every eval run):
1. `index` is 0..n-1, in list order. `doc_id` is the document's id.
2. `0 <= start < end <= len(doc.text)`. The context span contains `[start, end)`.
3. `text` is not blank. Unless `rewrites_text = True`, `text == doc.text[start:end]`.
4. The spans together cover at least `min_coverage` of the document's non-space characters: no text gets lost.
5. A blank document gives `[]`.
6. The same input always gives the same chunks.

**Why offsets matter.** The evaluation compares character spans, so every chunk needs to know exactly where it came from. LangChain splitters return plain text by default. Always build them with `add_start_index=True` and let `to_chunks` turn the result into spans. If a LangChain class can't give offsets, locate its pieces in reading order: `to_chunks` does that as a fallback.

## The LangChain adapter

`be/src/modules/chunking/infrastructure/langchain_adapter.py` bridges LangChain and our interface in both directions:

| Helper | Use |
|---|---|
| `to_chunks(doc, lc_docs, text_override=None)` | LangChain `Document`s → our chunks. Uses `metadata["start_index"]`, and otherwise searches forward from the previous chunk; raises if a piece isn't verbatim in the document. Pass `text_override=lambda d: ...` to index something other than the slice (then set `rewrites_text = True`). Extra metadata is kept in `chunk.meta`. |
| `as_lc_embeddings(self.deps.embedder)` | Our embedder as a LangChain `Embeddings`, for `SemanticChunker` and vector stores. Tests pass the offline `FakeEmbedder`. |
| `as_lc_llm(self.deps.llm)` | Our LLM as a LangChain `Runnable`, for LCEL chains (`prompt \| as_lc_llm(...)`). It uses the cached Claude adapter in real runs and `FakeLLM` in tests, so tests never call the API and reruns don't pay twice. |

The pattern every strategy follows (this exact code is tested in `tests/chunking/test_langchain_adapter.py`):

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter
from src.modules.chunking.infrastructure.langchain_adapter import to_chunks

def chunk(self, doc):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=self.params.chunk_size,
        chunk_overlap=self.params.overlap,
        separators=self.params.separators,
        keep_separator="end",      # separator stays with the left piece
        add_start_index=True,      # gives metadata["start_index"]
    )
    return to_chunks(doc, splitter.create_documents([doc.text]))
```

**Learn the framework by reading it.** The splitters are short and readable. The source is in `be/.venv/lib/python3.12/site-packages/`:
- `langchain_text_splitters/base.py`: `TextSplitter`, `_merge_splits` and `create_documents`. Every splitter inherits these.
- `langchain_text_splitters/character.py`: `CharacterTextSplitter`, `RecursiveCharacterTextSplitter`, and the per-language separators.
- `langchain_text_splitters/markdown.py`, `nltk.py`, `spacy.py`.
- `langchain_experimental/text_splitter.py`: `SemanticChunker`.

## Your workflow for each strategy

```bash
cd be
# 1. implement chunk() in the stub file (the class, Params and registration are already there)
# 2. see what it produces on a real document (or use the Playground page in the UI)
curl -s localhost:8000/api/v1/chunking/preview -H 'content-type: application/json' \
  -d '{"strategy":"recursive","dataset":"large/02_recursive","doc_id":"wikitexts"}' | jq '.stats, .problems'
# 3. contract tests until green (they were skipped while it raised NotImplementedError)
make test k=recursive
# 4. evaluate on its dataset against the fixed-size baseline, same k and questions
make eval D=large/02_recursive S=fixed_size P='size=800 overlap=100'
make eval D=large/02_recursive S=recursive  P='chunk_size=800 overlap=100'
# 5. sweep its main setting, then read the results in the UI (Compare page)
make sweep D=large/02_recursive S=recursive G='chunk_size=400,800,1200'
```

Then read [evaluation.md](evaluation.md) to decide whether the difference is real.

---

## recursive

**Dataset:** `large/02_recursive` (Chroma's mixed corpora: a speech, Wikipedia, chat logs, finance and PubMed text, all with real paragraph and line breaks).

**How it works.** Prefer to cut at the strongest boundary that still keeps a piece under `chunk_size`:
1. paragraphs (`\n\n`);
2. if a paragraph is too long, lines (`\n`);
3. then sentences (`. `);
4. then words (` `);
5. then anywhere (`""`).

Then merge neighbouring small pieces back together until the next one would push past the limit, carrying `overlap` characters into the next chunk. It respects structure when it can and enforces size when it must, which is why it's the default splitter in most RAG frameworks.

**Build it with LangChain.** It's the adapter example above, with `RecursiveCharacterTextSplitter`.

**What LangChain does inside** (`character.py` and `base.py`):
1. `_split_text(text, separators)` picks the first separator that occurs in the text and splits on it, keeping the separator attached (`keep_separator`).
2. Pieces under `chunk_size` are collected. A longer piece is split again, recursively, with the remaining separators.
3. `_merge_splits` joins neighbours until adding the next would pass `chunk_size`, then starts a new chunk. It seeds the new chunk with trailing pieces of the previous one, up to `chunk_overlap` characters, so overlap comes in whole pieces, never mid-word.
4. `create_documents(..., add_start_index=True)` finds each chunk's offset in the original text.

**Measured during development** (`large/02_recursive`, 200 questions, BM25, k=5, settings 800/100):

| Splitter | Mean chunk chars | Chunks | Recall |
|---|---|---|---|
| `fixed_size` | 794 | 2,068 | 0.834 |
| `RecursiveCharacterTextSplitter` | 555 | 2,644 | 0.783 |

LangChain stops a chunk *before* the limit, so at the same `chunk_size` its chunks are a third smaller, and smaller chunks give lower recall at the same k. **Compare strategies at equal mean chunk size**, not equal settings (see [evaluation.md](evaluation.md#step-4-make-the-comparison-fair)).

**Traps.**
- The default separators are `["\n\n", "\n", " ", ""]`, with no sentence level. Our `Params` default adds `". "`. Try both.
- `chunk_overlap` must be smaller than `chunk_size`, or LangChain raises. Clamp it, or validate it in `Params`.
- Keep `strip_whitespace=True` (the default). `to_chunks` also trims the edges of each span.

**Sweep:** `chunk_size` (400, 800, 1200), `overlap` (0, 100), separators with and without `". "`.

---

## sentence

**Dataset:** `large/03_sentence` (SciFact: the gold evidence is whole sentences in dense abstracts).

**How it works.** Never cut inside a sentence; group `sentences_per_chunk` sentences per chunk. **Sentence-window** mode (`window > 0`) goes further: index **one** sentence, so the search matches precisely, but return it with `window` neighbours on each side as the context span, so the LLM gets context.

**Build it with LangChain.** LangChain's sentence splitters find boundaries with a real NLP model, then *merge* sentences up to `chunk_size`:

```python
from langchain_text_splitters.nltk import NLTKTextSplitter   # pip install nltk; python -m nltk.downloader punkt_tab
splitter = NLTKTextSplitter(chunk_size=600, chunk_overlap=0, add_start_index=True)
return to_chunks(doc, splitter.create_documents([doc.text]))
```

There's no "N sentences per chunk" or window setting. For those, use the tokenizer underneath. NLTK's Punkt tokenizer returns offsets directly:

```python
from nltk.tokenize import PunktSentenceTokenizer
sents = list(PunktSentenceTokenizer().span_tokenize(doc.text))      # [(start, end), ...]
p = self.params
if p.window:                                                          # sentence-window mode
    return [self.make_chunk(doc, i, s, e,
                context_start=sents[max(0, i - p.window)][0],
                context_end=sents[min(len(sents) - 1, i + p.window)][1])
            for i, (s, e) in enumerate(sents)]
# TODO: groups of p.sentences_per_chunk, stepping by sentences_per_chunk - overlap_sentences
```

`SpacyTextSplitter` (`langchain_text_splitters.spacy`, needs `pip install spacy` and `en_core_web_sm`) is the same idea with spaCy. It's slower, and better on messy text.

**Traps.**
- Add `nltk` to `be/requirements.txt` when you use it, and download `punkt_tab` once.
- Abbreviations ("et al.", "Fig. 3") are why a model beats a regex here. Try both and compare.
- With a large window, two retrieved sentences can have overlapping windows. The evaluator merges identical context spans but not overlapping ones, so watch `precision`.

**Sweep:** `sentences_per_chunk` (1, 3, 5); then `window` (1, 2) with `sentences_per_chunk=1`. On SciFact, expect sentence-window to beat fixed-size on `precision` and `iou` at similar recall.

---

## markdown-header

**Dataset:** `large/04_document_structure` (Qasper papers rendered as Markdown with `#`, `##` and `###`; questions say "the paper", so scope = document).

**How it works.** Headings are the author's own chunk boundaries:
1. Never let a chunk span two sections.
2. Split sections longer than `max_chunk_chars` further.
3. Prepend the **heading path** (`Paper title > Method > Training`) to the indexed text. A chunk that only says "we use 3 layers" then also matches a query about the method.

**Build it with LangChain.** Two splitters in sequence: headers first, then size.

```python
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

levels = [("#", "h1"), ("##", "h2"), ("###", "h3"), ("####", "h4")][: self.params.max_heading_level]
sections = MarkdownHeaderTextSplitter(headers_to_split_on=levels, strip_headers=False).split_text(doc.text)
# -> [Document(page_content="## Method\n...", metadata={"h1": "Title", "h2": "Method"}), ...]
inner = RecursiveCharacterTextSplitter(chunk_size=self.params.max_chunk_chars, chunk_overlap=0,
                                       add_start_index=True)
chunks, hint = [], 0
for sec in sections:
    first_line = sec.page_content.split("\n", 1)[0]
    sec_start = locate(doc.text, first_line, hint)             # offset of the section in the doc
    ...  # TODO: section end = next section's start (or len(doc.text)); split doc.text[sec_start:sec_end]
         #       with `inner`, shift each start_index by sec_start; text = " > ".join(sec.metadata.values())
         #       + "\n" + body when prepend_heading_path; meta = sec.metadata
```

**What LangChain does inside** (`markdown.py`):
- It walks the text line by line, keeping a stack of the current headers.
- It starts a new `Document` whenever a header of a tracked level appears.
- It ignores `#` inside fenced code blocks.
- It rebuilds each section by joining its lines, which drops blank lines. So `page_content` is often **not verbatim**, and there's no `start_index`. That's why the sketch locates each section's first line and slices the original text itself.

**Traps.**
- Text before the first heading (often the abstract) is a section with empty metadata. Don't lose it.
- `rewrites_text` is already `True` on the class, because `prepend_heading_path` can change at run time.
- `MarkdownTextSplitter` is something else: a recursive splitter with Markdown-flavoured separators. It doesn't track the heading path.

**Sweep:** `prepend_heading_path` true/false (this shows the value of heading context directly), and `max_chunk_chars` (800, 1500, 3000).

---

## semantic

**Dataset:** `large/05_semantic` (QMSum meeting transcripts that drift between topics with no headings; scope = document). Each document's `meta.topics` holds the **gold topic segments** as character offsets.

**How it works.** Cut where the meaning changes:
1. Split into units (sentences, or one line per speaker turn).
2. Embed each unit together with `buffer` neighbours on each side, to smooth out noise.
3. Compute the cosine distance between consecutive units.
4. Cut wherever the distance is above the document's `breakpoint_percentile`.

**Build it with LangChain:**

```python
from langchain_experimental.text_splitter import SemanticChunker
from src.modules.chunking.infrastructure.langchain_adapter import as_lc_embeddings, to_chunks

chunker = SemanticChunker(
    as_lc_embeddings(self.deps.embedder),         # our injected embedder; FakeEmbedder in tests
    buffer_size=self.params.buffer,
    breakpoint_threshold_type="percentile",
    breakpoint_threshold_amount=self.params.breakpoint_percentile,
    sentence_split_regex=r"\n" if self.params.unit == "line" else r"(?<=[.?!])\s+",
    add_start_index=True,
)
chunks = to_chunks(doc, chunker.create_documents([doc.text]))
# TODO: enforce min_chunk_chars / max_chunk_chars (SemanticChunker has min_chunk_size, no max)
```

**What LangChain does inside** (`langchain_experimental/text_splitter.py`, about 300 lines):
1. `split_text` splits sentences with `sentence_split_regex`.
2. `combine_sentences` builds the `buffer_size` windows.
3. `calculate_cosine_distances` embeds the windows and measures neighbour distances.
4. `_calculate_breakpoint_threshold` turns `percentile`, `standard_deviation`, `interquartile` or `gradient` into a cut threshold.

It's the same mechanism as described above, so read the file.

**Traps.**
- **Cost.** Every unit gets embedded. The real model (bge-small, about 130 MB) downloads on first use. Start with `--max-questions 100`.
- The default regex splits on `.?!` followed by a space, so a transcript with no final periods becomes one giant "sentence". Use `\n` for `unit="line"`.
- The percentile is **per document**, so a document with no topic change still gets cut. That's what min/max sizes are for.
- `langchain-experimental` is being sunset by LangChain. It still works, but pin the version, and know that the algorithm is small enough to own if it disappears.
- Tests use `FakeEmbedder` (hashed bag-of-words), so the contract tests run offline. Real quality only shows in `make eval`.

**Sweep:** `breakpoint_percentile` (80, 90, 95), `buffer` (0, 1, 2), with `unit=line`. Compare with fixed-size at the same mean chunk size.

**Extra credit:** score your cut positions against `meta.topics`, for example the share of gold topic boundaries that have a cut within 200 characters.

---

## code-ast

**Dataset:** `large/06_code` (RepoQA: find a function from a natural-language description, among every file of 60 repos in 5 languages; scope = corpus).

**How it works.** A function is the natural unit of code. Cut at function and class boundaries, so a chunk is a whole function with its signature, plus the class line for methods. Code outside functions, such as imports and constants, is grouped into line windows.

**Build it with LangChain.** Language-aware separators:

```python
from langchain_text_splitters import Language, RecursiveCharacterTextSplitter

LANG = {"python": Language.PYTHON, "go": Language.GO, "java": Language.JAVA, "typescript": Language.TS,
        "javascript": Language.JS, "rust": Language.RUST, "cpp": Language.CPP}
lang = LANG.get(doc.meta.get("language", ""))
splitter = (RecursiveCharacterTextSplitter.from_language(lang, chunk_size=self.params.max_chunk_chars,
                                                          chunk_overlap=0, add_start_index=True)
            if lang else RecursiveCharacterTextSplitter(chunk_size=..., add_start_index=True))
return to_chunks(doc, splitter.create_documents([doc.text]))
```

**What LangChain does inside.** `get_separators_for_language(Language.PYTHON)` returns `["\nclass ", "\ndef ", "\n\tdef ", "\n\n", ...]`. It's the recursive splitter with separators that prefer to cut *before* a `class` or `def` line. There is **no parsing**, so it can't know where a function *ends*: a long function gets split, and two small ones can share a chunk.

**Going beyond LangChain.** For Python, the standard library's `ast` gives exact function spans:

```python
import ast
tree = ast.parse(doc.text)
line_start = [0] + [i + 1 for i, ch in enumerate(doc.text) if ch == "\n"]
for node in ast.walk(tree):
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        first = min([node.lineno] + [d.lineno for d in node.decorator_list])   # include decorators
        s = line_start[first - 1]
        e = line_start[node.end_lineno] if node.end_lineno < len(line_start) else len(doc.text)
```

A good exercise: use the LangChain splitter for every language, plus an `ast` path for Python, and compare `complete` (the whole function retrieved) between the two on Python questions (`question.meta.language`).

**Traps.**
- Files that don't parse (`SyntaxError`) must fall back to the splitter.
- With tree-sitter, node offsets are **bytes**; convert them to characters for non-ASCII files.
- The needle descriptions describe *behaviour*, so BM25 matches them poorly. Try `--retriever dense` here too.

**Sweep:** `max_chunk_chars` (1500, 3000, 6000), `include_class_header` true/false.

---

## table

**Dataset:** `large/07_tabular` (TAT-QA: a Markdown table plus paragraphs from annual reports; evidence is table rows and paragraphs; scope = document).

**How it works.** A row such as `| Cost of sales | $7 | $5 |` means nothing without its header (`| | 2019 | 2018 |`). So:
- keep rows whole;
- group `rows_per_chunk` rows per chunk;
- repeat the header row in every table chunk's indexed text;
- chunk the prose around the table separately.

**Build it with LangChain.** There's no Markdown-table splitter in `langchain-text-splitters`, which is itself a lesson in what a framework doesn't cover. Combine a recursive splitter that prefers row boundaries with a header override:

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter

lines = doc.text.split("\n")
header = next((l for l in lines if l.startswith("|")), "")            # the table's first row
splitter = RecursiveCharacterTextSplitter(
    chunk_size=..., chunk_overlap=0, add_start_index=True,
    separators=["\n\n", "\n| ", "\n", " "],                             # paragraphs, then rows
)
return to_chunks(doc, splitter.create_documents([doc.text]),
                 text_override=lambda d: (header + "\n" + d.page_content)
                                         if self.params.repeat_header and d.page_content.startswith("|")
                                         else d.page_content)
# TODO: rows_per_chunk is not a size in characters: either estimate chunk_size from the mean row
#       length, or split the table rows yourself and use the splitter only for the paragraphs
```

For real PDFs and HTML, LangChain loaders such as `UnstructuredFileLoader(mode="elements")` return tables as separate elements. That's worth knowing, though this dataset is already Markdown.

**Traps.**
- **Coverage.** The header line must be inside some chunk's *span*, not only in its indexed text.
- About 45% of TAT-QA questions are `aggregate`: they need arithmetic over several cells. Retrieval can only fetch the rows, so read `by_type` separately.
- **Saturation.** Documents are short (about 4 chunks each), so use `K=1` or `K=2` here (see [evaluation.md](evaluation.md#step-2-compare-against-the-baselines)).

**Sweep:** `rows_per_chunk` (1, 5, 20), `repeat_header` true/false, at `K=2`.

---

## parent-child

**Dataset:** `large/08_hierarchical` (CUAD contracts: long, with numbered sections such as `ARTICLE 7` and `7.3`; scope = document).

**How it works.** Small chunks match precisely, because one clause equals one topic. Big chunks give the LLM enough context ("Notwithstanding 7.1, ..."). Parent-child does both:
- Index small **children**.
- When a child is retrieved, return its **parent** as the context span.
- The evaluator drops duplicate parents: two children of the same parent count once, as the LLM would see it once.

**Build it with LangChain.** LangChain's `ParentDocumentRetriever` (in `langchain_classic.retrievers`) is a *retriever*, not a splitter:
- `parent_splitter` cuts big parents into a docstore;
- `child_splitter` cuts children into a vector store;
- a search over children returns the parents by id.

Our evaluator owns the retrieval step, so implement the **same mechanism** with the same two splitters:

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter

p = self.params
parent_splitter = RecursiveCharacterTextSplitter(chunk_size=p.parent_chars, chunk_overlap=0, add_start_index=True,
                                                 separators=[r"\n(?=ARTICLE|Section|\d+\.\d)", "\n\n", "\n", " "],
                                                 is_separator_regex=True)
child_splitter = RecursiveCharacterTextSplitter(chunk_size=p.child_chars, chunk_overlap=p.child_overlap,
                                                add_start_index=True)
chunks = []
for parent in parent_splitter.create_documents([doc.text]):
    ps = parent.metadata["start_index"]
    pe = ps + len(parent.page_content)
    for child in child_splitter.create_documents([parent.page_content]):
        cs = ps + child.metadata["start_index"]
        ...  # self.make_chunk(doc, len(chunks), cs, cs + len(child.page_content),
             #                 context_start=ps, context_end=pe, meta={"parent": [ps, pe]})
```

To learn the retriever API itself, build a `ParentDocumentRetriever` in a notebook with `InMemoryStore()` and `InMemoryVectorStore(as_lc_embeddings(...))` on one contract. Check that it returns the same parents as your strategy.

**Traps.**
- Children must stay **inside** their parent; the contract checks it. Split each parent separately, as in the sketch.
- `parent_mode="section"` uses section-aware separators (the regex above). `"fixed"` uses plain separators.
- Precision falls as parents grow. Look at `iou` and `retrieved_chars`, not only `recall`.

**Sweep:** `child_chars` (200, 300, 500) × `parent_chars` (1500, 3000) × `parent_mode`. Compare with fixed-size at `size = child_chars` (precise, little context) and at `size = parent_chars` (context, imprecise).

---

## proposition

**Dataset:** `large/09_proposition` (HotpotQA: Wikipedia intros full of "he", "it" and "the band"; multi-hop questions; scope = corpus).

**How it works.** A sentence like "He later moved to Columbia" is useless out of context. An LLM rewrites each paragraph into **propositions**: atomic, self-contained facts with the pronouns replaced, such as "Tsung-Dao Lee later moved to Columbia University". Each proposition is indexed, and its source paragraph is returned as the context span.

**Build it with LangChain.** An **LCEL** chain: Runnables composed with `|`.

```python
from langchain_core.prompts import ChatPromptTemplate
from src.modules.chunking.infrastructure.langchain_adapter import as_lc_llm

PROMPT = """Rewrite the paragraph below as a list of propositions.
Each proposition is one short, self-contained fact. Replace pronouns and vague references
("he", "the company", "this") with the full name from the paragraph or its title.
Return one proposition per line, nothing else.

Title: {title}

{paragraph}"""

chain = ChatPromptTemplate.from_template(PROMPT) | as_lc_llm(self.deps.llm)
paragraphs = ...  # (start, end) spans: split on blank lines, cap at max_paragraph_chars
answers = chain.batch([{"title": doc.title, "paragraph": doc.text[s:e]} for s, e in paragraphs])
for (s, e), answer in zip(paragraphs, answers):
    for line in answer.splitlines():
        prop = line.strip(" -•\t")
        ...  # self.make_chunk(doc, len(chunks), s, e, text=prop, meta={"proposition": True})
```

`chain.batch` runs the paragraphs concurrently, which is a Runnable feature you get for free.

**LangChain's own Claude integration**, to learn in a notebook, with structured output instead of parsing lines:

```python
from langchain_anthropic import ChatAnthropic
from pydantic import BaseModel

class Propositions(BaseModel):
    propositions: list[str]

model = ChatAnthropic(model="claude-opus-5-5").with_structured_output(Propositions)
chain = ChatPromptTemplate.from_template(PROMPT) | model        # returns Propositions objects
```

Inside the strategy, keep `as_lc_llm(self.deps.llm)`: tests stay offline, and every answer is cached on disk (`be/.cache/llm/`), so reruns are free.

**Traps.**
- **Cost and time.** One LLM call per paragraph. The first run over 2,000 questions (about 19,000 paragraphs, because scope = corpus) is expensive.
  - Start with the toy set, or cut the corpus with a `max_docs` setting, and `--max-questions 50`.
  - The model is `LLM_MODEL` in `be/.env` (default `claude-opus-5-5`, effort `low`). Whether a cheaper model like `claude-haiku-5-5` is good enough is your call: measure both on 50 questions.
- Credentials: `ANTHROPIC_API_KEY` or an `ant auth login` profile in your environment. Never put a key in `.env`.
- Every paragraph must produce at least one proposition, or coverage fails.

**Sweep:** proposition vs sentence-window vs fixed-size 300, on the same 100 questions. Watch the `multi` type: it needs two facts from two different paragraphs.

---

## contextual

**Dataset:** `large/10_contextual` (MultiHop-RAG: 609 news articles where questions name the source and date, e.g. "According to TechCrunch in October..."; a plain chunk doesn't say which article it came from; scope = corpus).

**How it works.** Before indexing, prepend each chunk with context about its document:

- **`metadata` mode (free):** add the title, source and date from `doc.title` and `doc.meta`. This is the "contextual chunk headers" technique.
- **`llm` mode:** ask an LLM for one or two sentences that situate the chunk within the whole document. This is Anthropic's *contextual retrieval*.

**Build it with LangChain:**

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_text_splitters import RecursiveCharacterTextSplitter

base = RecursiveCharacterTextSplitter(chunk_size=self.params.chunk_size, chunk_overlap=self.params.overlap,
                                      add_start_index=True)
pieces = base.create_documents([doc.text])
m = doc.meta
header = f"{doc.title} | {m.get('source', '')} | {str(m.get('published_at', ''))[:10]}"

if self.params.mode == "metadata":
    return to_chunks(doc, pieces, text_override=lambda d: f"{header}\n\n{d.page_content}")

prompt = ChatPromptTemplate.from_messages([
    ("system", "<document>\n{document}\n</document>"),          # identical for every chunk of the doc
    ("human", "Here is a chunk from the document:\n<chunk>\n{chunk}\n</chunk>\n"
              "Write one or two sentences that situate this chunk within the overall document, "
              "to improve search retrieval. Answer with only those sentences."),
])
contexts = (prompt | as_lc_llm(self.deps.llm)).batch([{"document": doc.text, "chunk": d.page_content}
                                                      for d in pieces])
...  # to_chunks with text_override: header + context + chunk (map each piece to its context)
```

**Traps.**
- In `llm` mode the document is the same for every chunk, so it belongs in a cached prompt prefix (prompt caching makes repeated reads about a tenth of the price). `as_lc_llm` flattens the prompt to text; to use caching, extend `AnthropicLLM.complete` to send `system=` with `cache_control`, or try `ChatAnthropic` with cache control in a notebook first.
- The header must not change `start` or `end`: they still point at the slice.
- 245 questions are `null_query` (unanswerable). They have no retrieval metrics but are stored, so you can look at what was retrieved.

**Sweep:** fixed-size vs contextual-metadata vs contextual-llm at the same `chunk_size`, on the same questions. The metadata header usually gives the largest jump on this dataset, for free.
