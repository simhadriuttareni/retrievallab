from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    app_name: str = "RetrievalLab"
    debug: bool = False

    # Storage paths
    data_dir: Path = Path("data")
    raw_dir: Path = Path("data/raw")
    processed_dir: Path = Path("data/processed")
    sqlite_path: Path = Path("data/retrievallab.db")
    eval_testset_path: Path = Path("evals/testset.json")
    eval_results_json: Path = Path("evals/results/eval_table.json")
    eval_results_md: Path = Path("evals/results/eval_table.md")
    frontend_eval_json: Path = Path("frontend/public/eval-results.json")
    cache_dir: Path = Path("evals/results/cache")

    # Retrieval / chunking
    chunk_size: int = 450
    chunk_overlap: int = 60
    dense_dim: int = 256
    top_k: int = 5
    candidate_k: int = 12

    # Vector store: "local" (zero external deps) or "qdrant"
    vector_backend: str = "local"
    qdrant_url: str = ":memory:"
    qdrant_api_key: str = ""
    qdrant_collection: str = "retrievallab_chunks"

    # LLM / Embeddings (optional external API; falls back to deterministic grounded synthesis offline)
    llm_provider: str = "local"  # "local" | "groq" | "openai"
    llm_api_key: str = ""
    llm_model: str = "llama-3.1-8b-instant"
    embed_provider: str = "local"  # "local" | "cohere" | "openai"
    embed_api_key: str = ""

    # Rate limiting
    rate_limit_per_min: int = 30
    daily_global_cap: int = 1000

    # CORS
    cors_origins: str = "*"

    def ensure_dirs(self) -> None:
        for p in (
            self.data_dir,
            self.raw_dir,
            self.processed_dir,
            self.eval_results_json.parent,
            self.frontend_eval_json.parent,
            self.cache_dir,
        ):
            p.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_dirs()