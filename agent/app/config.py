from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://localmind:localmind@localhost:5432/localmind"

    agent_port: int = 8000
    agent_shared_secret: str = "dev-secret"
    agent_scan_exclude: str = ".git,node_modules,dist,build,.venv,__pycache__,.next,target"

    embedding_model: str = "intfloat/multilingual-e5-base"
    embedding_dim: int = 768
    # e5-family models require prefixes; leave empty for models that don't
    embedding_query_prefix: str = "query: "
    embedding_passage_prefix: str = "passage: "

    llm_provider: str = "gemini"  # openai | anthropic | gemini
    llm_model: str = "gemini-3.5-flash-lite"
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    gemini_api_key: str = ""

    # RAG tuning
    rag_top_k: int = 8
    rag_fetch_k: int = 30           # candidates before rerank
    rag_rerank_min_score: float = 0.25  # min relevance score (vector score when reranker is off, reranker probability when on)
    rag_use_reranker: bool = True
    # multilingual cross-encoder; empty string disables reranking
    reranker_model: str = "BAAI/bge-reranker-v2-m3"
    rag_max_rewrites: int = 1       # query rewrite attempts when results are weak
    chunk_size: int = 900
    chunk_overlap: int = 150

    @property
    def scan_exclude_dirs(self) -> set[str]:
        return {s.strip() for s in self.agent_scan_exclude.split(",") if s.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
