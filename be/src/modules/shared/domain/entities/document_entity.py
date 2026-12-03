from typing import Any

from pydantic import BaseModel, Field


class DocumentEntity(BaseModel):
    """One document of a dataset's corpus."""

    id: str
    title: str = ""
    text: str
    meta: dict[str, Any] = Field(default_factory=dict)


class DatasetEntity(BaseModel):
    """A dataset folder: datasets/<tier>/<name>/ (tier = toy | large)."""

    name: str  # "01_fixed_size"
    tier: str  # "toy" | "large"
    strategy: str = ""  # the strategy this dataset was built to stress
    source: str = ""
    license: str = ""
    url: str = ""
    scope: str = "corpus"  # "corpus" | "document": where retrieval searches
    docs: int = 0
    chars: int = 0
    questions: int = 0
    question_types: dict[str, int] = Field(default_factory=dict)
    notes: str = ""

    @property
    def key(self) -> str:
        return f"{self.tier}/{self.name}"
