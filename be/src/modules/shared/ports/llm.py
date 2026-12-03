from abc import ABC, abstractmethod


class ILLM(ABC):
    """A text-in, text-out LLM. Used by proposition and contextual chunking."""

    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def complete(self, prompt: str, *, system: str | None = None, max_tokens: int = 4000) -> str:
        """Return the model's text answer. Implementations should cache answers:
        an eval re-chunks the same documents many times."""
