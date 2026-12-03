import hashlib
import json
from functools import lru_cache

from src.configs import config, get_logger
from src.modules.shared.ports import ILLM

log = get_logger(__name__)


class AnthropicLLM(ILLM):
    """Claude through the official Anthropic SDK, with an on-disk answer cache.

    Credentials come from the environment (ANTHROPIC_API_KEY, or an
    `ant auth login` profile). Every call costs money: run proposition and
    contextual chunking on a small --max-questions sample first.
    """

    def __init__(self, model: str | None = None, effort: str | None = None):
        import anthropic  # imported lazily: only strategies that need an LLM pay for it

        self.model = model or config.llm_model
        self.effort = effort or config.llm_effort
        self._client = anthropic.Anthropic()
        self._cache_dir = config.llm_cache_dir
        self._cache_dir.mkdir(parents=True, exist_ok=True)

    @property
    def name(self) -> str:
        return self.model

    def complete(self, prompt: str, *, system: str | None = None, max_tokens: int = 4000) -> str:
        key = hashlib.sha256(json.dumps([self.model, self.effort, system, prompt]).encode()).hexdigest()
        cached = self._cache_dir / f"{key}.txt"
        if cached.exists():
            return cached.read_text(encoding="utf-8")

        kwargs = {}
        if system:
            kwargs["system"] = system
        # Server-side refusal fallback: if the model declines, the API re-runs
        # the request on a fallback model inside the same call.
        response = self._client.beta.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            output_config={"effort": self.effort},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            messages=[{"role": "user", "content": prompt}],
            **kwargs,
        )
        if response.stop_reason == "refusal":
            raise RuntimeError(f"LLM refused the request ({response.stop_details})")
        if response.stop_reason == "max_tokens":
            log.warning("LLM answer hit max_tokens", extra={"max_tokens": max_tokens})
        text = "".join(b.text for b in response.content if b.type == "text")
        cached.write_text(text, encoding="utf-8")
        return text


@lru_cache(maxsize=1)
def get_llm() -> ILLM:
    return AnthropicLLM()
