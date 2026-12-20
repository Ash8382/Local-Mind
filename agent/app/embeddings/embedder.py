import asyncio
from functools import lru_cache

from app.config import get_settings


class Embedder:
    """Local sentence-transformers embedder, loaded lazily on first use."""

    def __init__(self) -> None:
        self._model = None

    def _load(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            settings = get_settings()
            self._model = SentenceTransformer(settings.embedding_model)
        return self._model

    def _encode(self, texts: list[str], prefix: str) -> list[list[float]]:
        model = self._load()
        vectors = model.encode(
            [prefix + t for t in texts],
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return vectors.tolist()

    async def embed_passages(self, texts: list[str]) -> list[list[float]]:
        settings = get_settings()
        return await asyncio.to_thread(
            self._encode, texts, settings.embedding_passage_prefix
        )

    async def embed_query(self, text: str) -> list[float]:
        settings = get_settings()
        vectors = await asyncio.to_thread(
            self._encode, [text], settings.embedding_query_prefix
        )
        return vectors[0]


@lru_cache
def get_embedder() -> Embedder:
    return Embedder()
