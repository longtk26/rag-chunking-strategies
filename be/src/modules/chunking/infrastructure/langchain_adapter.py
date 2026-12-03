"""Glue between LangChain and our chunking interface (the Adapter pattern).

LangChain splitters return `Document(page_content, metadata)`; we need
ChunkEntity spans with exact character offsets. LangChain components that
need a model take LangChain objects (`Embeddings`, a Runnable); we inject our
own IEmbedder / ILLM so the same strategy runs offline in tests with fakes
and uses the cached Claude adapter in real runs.

    chunks = to_chunks(doc, splitter.create_documents([doc.text]))      # with add_start_index=True
    chunker = SemanticChunker(as_lc_embeddings(self.deps.embedder))
    chain = prompt | as_lc_llm(self.deps.llm) | StrOutputParser()
"""

from collections.abc import Iterable
from typing import Any

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.runnables import RunnableLambda

from src.modules.shared.domain.entities import ChunkEntity, DocumentEntity
from src.modules.shared.ports import ILLM, IEmbedder


def locate(text: str, piece: str, hint: int = 0) -> int:
    """Start offset of `piece` in `text`, searching forward from `hint` first
    (pieces come in reading order, so repeated phrases resolve correctly)."""
    pos = text.find(piece, hint)
    if pos == -1:
        pos = text.find(piece)
    return pos


def to_chunks(doc: DocumentEntity, lc_docs: Iterable[Document], *, text_override: Any = None) -> list[ChunkEntity]:
    """LangChain Documents -> verbatim ChunkEntity list.

    Uses metadata["start_index"] when the splitter was built with
    add_start_index=True and it is correct, else searches forward from the
    previous chunk. Raises if a piece is not in the document verbatim (some
    splitters, e.g. MarkdownHeaderTextSplitter with strip_headers, rebuild
    text: locate their pieces line by line instead).

    text_override: optional callable (Document) -> str for the indexed text
    (e.g. prepend metadata["Header 1"]); then set rewrites_text = True.
    """
    chunks: list[ChunkEntity] = []
    hint = 0
    for d in lc_docs:
        piece = d.page_content
        if not piece.strip():
            continue
        start = d.metadata.get("start_index", -1)
        if start is None or start < 0 or doc.text[start : start + len(piece)] != piece:
            start = locate(doc.text, piece, hint)
        if start < 0:
            raise ValueError(f"LangChain piece not found verbatim in {doc.id!r}: {piece[:60]!r}")
        # trim whitespace at the edges so spans match what fixed_size produces
        s, e = start, start + len(piece)
        while s < e and doc.text[s].isspace():
            s += 1
        while e > s and doc.text[e - 1].isspace():
            e -= 1
        text = text_override(d) if text_override else doc.text[s:e]
        chunks.append(
            ChunkEntity(
                doc_id=doc.id,
                index=len(chunks),
                start=s,
                end=e,
                text=text,
                meta={k: v for k, v in d.metadata.items() if k != "start_index"},
            )
        )
        hint = start + 1
    return chunks


class _EmbeddingsAdapter(Embeddings):
    def __init__(self, embedder: IEmbedder):
        self.embedder = embedder

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self.embedder.embed(texts).tolist()

    def embed_query(self, text: str) -> list[float]:
        return self.embedder.embed_query(text).tolist()


def as_lc_embeddings(embedder: IEmbedder) -> Embeddings:
    """Our IEmbedder as a LangChain `Embeddings` (for SemanticChunker, vector stores...)."""
    return _EmbeddingsAdapter(embedder)


def as_lc_llm(llm: ILLM) -> RunnableLambda:
    """Our ILLM as a LangChain Runnable: takes a prompt value (or string),
    returns the answer string. Drop-in where you'd put ChatAnthropic in a chain:

        chain = ChatPromptTemplate.from_template(PROMPT) | as_lc_llm(self.deps.llm)
        answer = chain.invoke({"paragraph": text})

    (With ChatAnthropic you'd add `| StrOutputParser()`; this one already returns str.)"""

    def call(prompt: Any) -> str:
        return llm.complete(prompt.to_string() if hasattr(prompt, "to_string") else str(prompt))

    return RunnableLambda(call, name=f"ILLM({llm.name})")
