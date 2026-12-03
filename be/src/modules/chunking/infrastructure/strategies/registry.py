"""Strategy registry and factory.

    @register                      # adds the class under its `name`
    class MyStrategy(IChunkingStrategy): ...

    factory.create("fixed_size", {"size": 300})  -> a ready FixedSizeStrategy

The factory is the only place that knows the concrete classes: the evaluation
runner and the routers ask it for a strategy by name.
"""

from functools import lru_cache
from typing import Annotated, Any

from fastapi import Depends
from pydantic import ValidationError

from src.libs.exceptions import BadRequestException, ErrorCode, NotFoundException
from src.modules.chunking.ports.output import IChunkingStrategy, StrategyDeps
from src.modules.shared.domain.entities import DocumentEntity

_REGISTRY: dict[str, type[IChunkingStrategy]] = {}


def register(cls: type[IChunkingStrategy]) -> type[IChunkingStrategy]:
    if cls.name in _REGISTRY and _REGISTRY[cls.name] is not cls:
        raise ValueError(f"two strategies are named {cls.name!r}")
    _REGISTRY[cls.name] = cls
    return cls


def all_strategies() -> dict[str, type[IChunkingStrategy]]:
    from . import _load_all  # noqa: F401  (imports every strategy module)

    return dict(_REGISTRY)


class _Probe(Exception):
    """Raised by probe dependencies: reaching one proves chunk() is implemented."""


def _probe_deps() -> StrategyDeps:
    def boom():
        raise _Probe()

    return StrategyDeps(embedder_factory=boom, llm_factory=boom)


_PROBE_DOC = DocumentEntity(
    id="probe",
    title="Probe",
    text=(
        "# Probe\n\nThe first sentence is here. The second one follows.\n\n"
        "| a | b |\n|---|---|\n| 1 | 2 |\n\ndef f():\n    return 1\n"
    ),
)


@lru_cache(maxsize=64)
def is_implemented(name: str) -> bool:
    """True unless chunk() raises NotImplementedError on a tiny document."""
    cls = all_strategies()[name]
    try:
        cls(cls.Params(), _probe_deps()).chunk(_PROBE_DOC)
    except NotImplementedError:
        return False
    except Exception:  # _Probe, or a bug: either way it is past the stub
        return True
    return True


def default_deps() -> StrategyDeps:
    from src.modules.shared.infrastructure.adapters.anthropic_llm import get_llm
    from src.modules.shared.infrastructure.adapters.fastembed_embedder import get_embedder

    return StrategyDeps(embedder_factory=get_embedder, llm_factory=get_llm)


class ChunkingStrategyFactory:
    def __init__(self):
        self.deps = default_deps()

    def classes(self) -> dict[str, type[IChunkingStrategy]]:
        return all_strategies()

    def get_class(self, name: str) -> type[IChunkingStrategy]:
        cls = all_strategies().get(name)
        if cls is None:
            raise NotFoundException(
                f"Unknown strategy '{name}'", ErrorCode.STRATEGY_NOT_FOUND, {"available": sorted(all_strategies())}
            )
        return cls

    def create(self, name: str, params: dict[str, Any] | None = None) -> IChunkingStrategy:
        cls = self.get_class(name)
        try:
            p = cls.Params(**(params or {}))
        except ValidationError as e:
            raise BadRequestException(
                f"Invalid parameters for '{name}'",
                ErrorCode.INVALID_STRATEGY_PARAMS,
                {"errors": e.errors(include_url=False, include_context=False)},
            ) from e
        return cls(p, self.deps)


ChunkingStrategyFactoryDep = Annotated[ChunkingStrategyFactory, Depends(ChunkingStrategyFactory)]
