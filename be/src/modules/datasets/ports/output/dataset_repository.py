from abc import ABC, abstractmethod

from src.modules.shared.domain.entities import DatasetEntity, DocumentEntity, QuestionEntity


class IDatasetRepository(ABC):
    """Reads datasets built by `make data` (read-only)."""

    @abstractmethod
    def list_all(self) -> list[DatasetEntity]: ...

    @abstractmethod
    def get(self, key: str) -> DatasetEntity | None:
        """key = "<tier>/<name>", e.g. "large/01_fixed_size"."""

    @abstractmethod
    def documents(self, key: str) -> dict[str, DocumentEntity]: ...

    @abstractmethod
    def questions(self, key: str) -> list[QuestionEntity]: ...
