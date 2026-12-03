from abc import ABC, abstractmethod
from typing import Any

from src.modules.shared.domain.entities import EvalRunEntity, EvalRunStatus, QuestionResultEntity


class IEvalRunRepository(ABC):
    @abstractmethod
    def create(self, run: EvalRunEntity) -> EvalRunEntity: ...

    @abstractmethod
    def get(self, run_id: int) -> EvalRunEntity | None: ...

    @abstractmethod
    def list_runs(
        self,
        *,
        dataset: str | None = None,
        strategy: str | None = None,
        status: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[EvalRunEntity], int]: ...

    @abstractmethod
    def list_completed(self) -> list[EvalRunEntity]: ...

    @abstractmethod
    def update(
        self,
        run_id: int,
        *,
        status: EvalRunStatus | None = None,
        progress: float | None = None,
        error: str | None = None,
        metrics: dict[str, Any] | None = None,
        finished: bool = False,
    ) -> None: ...

    @abstractmethod
    def add_results(self, run_id: int, results: list[QuestionResultEntity]) -> None: ...

    @abstractmethod
    def list_results(
        self,
        run_id: int,
        *,
        qtype: str | None = None,
        outcome: str | None = None,
        sort: str = "recall_asc",
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[QuestionResultEntity], int]: ...

    @abstractmethod
    def get_result(self, run_id: int, question_id: str) -> QuestionResultEntity | None: ...

    @abstractmethod
    def results_for(self, run_id: int) -> list[QuestionResultEntity]: ...

    @abstractmethod
    def delete(self, run_id: int) -> bool: ...
