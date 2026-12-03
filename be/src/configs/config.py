from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BE_ROOT = Path(__file__).resolve().parents[2]


class Config(BaseSettings):
    app_name: str = "RAG Chunking Lab API"
    port: int = 8000
    db_url: str = "postgresql://rag:rag@127.0.0.1:5434/rag_chunking"
    # where datasets/toy and datasets/large live (built by `make data` at the repo root)
    datasets_dir: Path = BE_ROOT.parent / "datasets"
    cors_origins: list[str] = ["http://localhost:3100", "http://127.0.0.1:3100"]
    rate_limit_default: str = "120/minute"
    rate_limit_heavy: str = "30/minute"  # starting an eval run, chunk previews of big docs
    log_level: str = "INFO"
    log_json: bool = False
    # embeddings (semantic chunking, dense retrieval): fastembed ONNX model, downloaded on first use
    embed_model: str = "BAAI/bge-small-en-v1.5"
    # LLM (proposition, contextual chunking): Anthropic API, credentials from the environment
    llm_model: str = "claude-opus-5-5"
    llm_effort: str = "low"  # low | medium | high: chunk rewriting is a simple task
    llm_cache_dir: Path = BE_ROOT / ".cache" / "llm"  # LLM answers are cached on disk by prompt hash

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


config = Config()
