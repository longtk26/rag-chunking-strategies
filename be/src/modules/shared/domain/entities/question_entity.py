from typing import Any

from pydantic import BaseModel, Field


class EvidenceEntity(BaseModel):
    doc: str  # document id
    start: int
    text: str

    @property
    def end(self) -> int:
        return self.start + len(self.text)


class QuestionEntity(BaseModel):
    id: str
    question: str
    answer: str
    type: str  # single | boundary | multi | context | coref | aggregate | unanswerable
    evidence: list[EvidenceEntity] = Field(default_factory=list)
    meta: dict[str, Any] = Field(default_factory=dict)

    @property
    def doc_ids(self) -> set[str]:
        """Documents this question is about (evidence docs, or meta.doc for
        unanswerable questions in document-scoped datasets)."""
        ids = {e.doc for e in self.evidence}
        if not ids and self.meta.get("doc"):
            ids.add(self.meta["doc"])
        return ids
