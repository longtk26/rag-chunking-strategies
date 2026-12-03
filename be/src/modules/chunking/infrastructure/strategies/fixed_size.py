from typing import Literal

from pydantic import Field, model_validator

from src.modules.chunking.ports.output import IChunkingStrategy, StrategyParams
from src.modules.shared.domain.entities import ChunkEntity, DocumentEntity

from .registry import register


class FixedSizeParams(StrategyParams):
    size: int = Field(500, ge=20, le=20000, description="Chunk length, in `unit`s")
    overlap: int = Field(50, ge=0, description="How much consecutive chunks share, in `unit`s")
    unit: Literal["chars", "words"] = Field("chars", description="Count characters or whitespace-separated words")
    snap_to_whitespace: bool = Field(
        True, description="chars only: move each cut back to the nearest space so words are not split"
    )

    @model_validator(mode="after")
    def _overlap_smaller_than_size(self):
        if self.overlap >= self.size:
            raise ValueError("overlap must be smaller than size")
        return self


@register
class FixedSizeStrategy(IChunkingStrategy):
    """REFERENCE IMPLEMENTATION. Read this one before writing your own.

    Slide a window of `size` along the text, stepping by `size - overlap`.
    Every other strategy is a smarter way to choose where the cuts go.
    """

    name = "fixed_size"
    title = "Fixed-size"
    summary = "Cut every N characters or words, with optional overlap."
    target_dataset = "01_fixed_size"
    Params = FixedSizeParams

    params: FixedSizeParams  # narrows the type for editors

    def chunk(self, doc: DocumentEntity) -> list[ChunkEntity]:
        if self.params.unit == "words":
            spans = self._word_spans(doc.text)
        else:
            spans = self._char_spans(doc.text)
        chunks: list[ChunkEntity] = []
        for start, end in spans:
            # trim surrounding whitespace so chunks never start/end with blanks
            while start < end and doc.text[start].isspace():
                start += 1
            while end > start and doc.text[end - 1].isspace():
                end -= 1
            if start < end:
                chunks.append(self.make_chunk(doc, len(chunks), start, end))
        return chunks

    def _char_spans(self, text: str) -> list[tuple[int, int]]:
        size, overlap = self.params.size, self.params.overlap
        spans, start, n = [], 0, len(text)
        while start < n:
            end = min(start + size, n)
            if self.params.snap_to_whitespace and end < n:
                # look back (at most a quarter of the size) for a space to cut at
                cut = text.rfind(" ", start + size * 3 // 4, end)
                if cut > start:
                    end = cut
            spans.append((start, end))
            if end >= n:
                break
            # the next window starts `overlap` before this one ended, but must
            # move forward, or a tiny size/overlap combination loops forever
            nxt = max(end - overlap, start + 1)
            if self.params.snap_to_whitespace and overlap and not text[nxt - 1].isspace():
                # don't start mid-word: skip ahead to the next word (staying before `end`)
                space = text.find(" ", nxt, end)
                nxt = space + 1 if space != -1 else nxt
            start = nxt
        return spans

    def _word_spans(self, text: str) -> list[tuple[int, int]]:
        # (start, end) of every word, then group words into windows
        words, i, n = [], 0, len(text)
        while i < n:
            while i < n and text[i].isspace():
                i += 1
            j = i
            while j < n and not text[j].isspace():
                j += 1
            if j > i:
                words.append((i, j))
            i = j
        size, step = self.params.size, self.params.size - self.params.overlap
        spans = []
        for w in range(0, len(words), step):
            group = words[w : w + size]
            spans.append((group[0][0], group[-1][1]))
            if w + size >= len(words):
                break
        return spans
