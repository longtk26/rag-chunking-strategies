from pydantic import Field

from src.modules.chunking.ports.output import IChunkingStrategy, StrategyParams
from src.modules.shared.domain.entities import ChunkEntity, DocumentEntity

from .registry import register


class CodeAstParams(StrategyParams):
    max_chunk_chars: int = Field(3000, ge=200, description="Functions longer than this are split by lines")
    include_class_header: bool = Field(True, description="Index methods with their class line (rewrites text)")
    fallback_lines: int = Field(60, ge=5, description="Lines per chunk for code outside functions / unknown languages")


@register
class CodeAstStrategy(IChunkingStrategy):
    """TODO: implement me. Guide: docs/chunking-guide.md#code-ast

    LangChain: RecursiveCharacterTextSplitter.from_language(Language.PYTHON, ...) splits on language
    separators (not an AST); compare with Python's ast module for whole functions.

    Parse the source and cut at function and class boundaries, so a chunk is a whole function with
    its signature; fall back to lines for unknown languages.
    """

    name = "code_ast"
    title = "Code (AST)"
    summary = (
        "Parse the source and cut at function and class boundaries, so a chunk is a whole function "
        "with its signature; fall back to lines for unknown languages."
    )
    target_dataset = "06_code"
    Params = CodeAstParams
    rewrites_text = True  # when include_class_header is on

    params: CodeAstParams

    def chunk(self, doc: DocumentEntity) -> list[ChunkEntity]:
        raise NotImplementedError("code_ast: not implemented yet, see docs/chunking-guide.md#code-ast")
