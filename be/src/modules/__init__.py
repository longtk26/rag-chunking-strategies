# Import every ORM model here so Alembic autogenerate can see it.
from src.modules.shared.infrastructure.models import EvalRunModel, QuestionResultModel

__all__ = ["EvalRunModel", "QuestionResultModel"]
