"""The LangChain adapter must turn splitter output into contract-valid chunks.
This is also the worked example of the pattern every strategy uses."""

from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.modules.chunking.infrastructure.langchain_adapter import as_lc_embeddings, as_lc_llm, locate, to_chunks
from src.modules.chunking.infrastructure.validation import validate_chunks
from src.modules.chunking.ports.output import IChunkingStrategy
from src.modules.shared.domain.entities import DocumentEntity


class _Verbatim(IChunkingStrategy):  # stand-in class for validate_chunks' contract knobs
    name, title, summary = "t", "t", "t"

    def chunk(self, doc):  # pragma: no cover
        return []


def test_recursive_splitter_through_adapter(sample_doc):
    splitter = RecursiveCharacterTextSplitter(chunk_size=80, chunk_overlap=20, add_start_index=True)
    chunks = to_chunks(sample_doc, splitter.create_documents([sample_doc.text]))
    assert validate_chunks(_Verbatim, sample_doc, chunks) == []


def test_repeated_text_resolves_in_reading_order():
    doc = DocumentEntity(id="d", text="Same line here.\n\nSame line here.\n\nSame line here.")
    splitter = RecursiveCharacterTextSplitter(chunk_size=16, chunk_overlap=0)  # no start_index
    starts = [c.start for c in to_chunks(doc, splitter.create_documents([doc.text]))]
    assert starts == [0, 17, 34]
    assert locate(doc.text, "Same line here.", 1) == 17


def test_text_override_for_headers():
    doc = DocumentEntity(id="d", text="alpha beta gamma delta")
    splitter = RecursiveCharacterTextSplitter(chunk_size=11, chunk_overlap=0, add_start_index=True)
    chunks = to_chunks(doc, splitter.create_documents([doc.text]), text_override=lambda d: "H\n" + d.page_content)
    assert all(c.text.startswith("H\n") for c in chunks) and doc.text[chunks[0].start : chunks[0].end] == "alpha beta"


def test_embeddings_and_llm_adapters(fake_deps):
    emb = as_lc_embeddings(fake_deps.embedder)
    assert len(emb.embed_documents(["a b", "c"])) == 2 and len(emb.embed_query("a")) == 256
    from langchain_core.prompts import ChatPromptTemplate

    chain = ChatPromptTemplate.from_template("Rewrite:\n\n{p}") | as_lc_llm(fake_deps.llm)
    assert chain.invoke({"p": "One fact. Two facts."}).splitlines() == ["One fact.", "Two facts."]
