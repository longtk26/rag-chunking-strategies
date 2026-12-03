import json
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import Depends

from src.configs import config, get_logger
from src.modules.datasets.ports.output import IDatasetRepository
from src.modules.shared.domain.entities import DatasetEntity, DocumentEntity, QuestionEntity

log = get_logger(__name__)
TIERS = ("toy", "large")


def _read_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


@lru_cache(maxsize=4)
def _load_documents(path: str) -> dict[str, DocumentEntity]:
    """Cached per dataset folder: the big corpora take seconds to parse."""
    p = Path(path)
    if (p / "corpus.jsonl").is_file():
        docs = [DocumentEntity(**d) for d in _read_jsonl(p / "corpus.jsonl")]
    else:  # toy layout: corpus/<files>, doc id = "corpus/<file>"
        docs = [
            DocumentEntity(id=f.relative_to(p).as_posix(), title=f.stem, text=f.read_text(encoding="utf-8"))
            for f in sorted((p / "corpus").rglob("*"))
            if f.is_file() and not f.name.startswith(".")
        ]
    log.info("loaded corpus", extra={"dataset": p.name, "docs": len(docs)})
    return {d.id: d for d in docs}


@lru_cache(maxsize=8)
def _load_questions(path: str) -> list[QuestionEntity]:
    return [QuestionEntity(**q) for q in _read_jsonl(Path(path) / "questions.jsonl")]


class JsonlDatasetRepository(IDatasetRepository):
    def __init__(self, root: Path | None = None):
        self.root = root or config.datasets_dir

    def _dir(self, key: str) -> Path | None:
        tier, _, name = key.partition("/")
        if tier not in TIERS or not name or "/" in name or name.startswith("."):
            return None
        d = self.root / tier / name
        return d if (d / "questions.jsonl").is_file() else None

    def list_all(self) -> list[DatasetEntity]:
        out = []
        for tier in TIERS:
            base = self.root / tier
            if base.is_dir():
                for d in sorted(base.iterdir()):
                    ds = self.get(f"{tier}/{d.name}")
                    if ds:
                        out.append(ds)
        return out

    def get(self, key: str) -> DatasetEntity | None:
        d = self._dir(key)
        if d is None:
            return None
        tier, name = key.split("/", 1)
        meta = json.loads((d / "meta.json").read_text()) if (d / "meta.json").is_file() else {}
        if not meta:  # toy sets have no meta.json: count on the fly (they are tiny)
            qs = _load_questions(str(d))
            docs = _load_documents(str(d))
            types: dict[str, int] = {}
            for q in qs:
                types[q.type] = types.get(q.type, 0) + 1
            meta = {
                "strategy": name.split("_", 1)[-1],
                "source": "hand-written",
                "scope": "corpus",
                "docs": len(docs),
                "chars": sum(len(x.text) for x in docs.values()),
                "questions": len(qs),
                "question_types": types,
            }
        fields = {k: v for k, v in meta.items() if k in DatasetEntity.model_fields and k not in ("name", "tier")}
        return DatasetEntity(name=name, tier=tier, **fields)

    def documents(self, key: str) -> dict[str, DocumentEntity]:
        d = self._dir(key)
        return _load_documents(str(d)) if d else {}

    def questions(self, key: str) -> list[QuestionEntity]:
        d = self._dir(key)
        return _load_questions(str(d)) if d else []


IDatasetRepoDep = Annotated[IDatasetRepository, Depends(JsonlDatasetRepository)]
