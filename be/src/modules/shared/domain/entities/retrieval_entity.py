from pydantic import BaseModel


class RetrievedChunkEntity(BaseModel):
    rank: int  # 1 = best
    score: float
    doc_id: str
    chunk_index: int
    start: int  # the returned (context) span, what the LLM would read
    end: int
