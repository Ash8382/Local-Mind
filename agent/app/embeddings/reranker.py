import asyncio
import logging
from functools import lru_cache

from app.config import get_settings
from app.core.models import SourceChunk

log = logging.getLogger(__name__)


class Reranker:
    """Local cross-encoder reranker, loaded lazily on first use."""

    def __init__(self) -> None:
        self._model = None

    def _load(self):
        if self._model is None:
            from sentence_transformers import CrossEncoder

            self._model = CrossEncoder(get_settings().reranker_model)
        return self._model

    async def rerank(
        self, query: str, candidates: list[SourceChunk], top_k: int
    ) -> list[SourceChunk]:
        if not candidates:
            return []
        try:
            pairs = [(query, c.content) for c in candidates]
            scores = await asyncio.to_thread(self._load().predict, pairs)
        except Exception:
            # Reranker is an optimization; never fail the whole query on it.
            log.warning("reranker failed, keeping vector order", exc_info=True)
            return candidates[:top_k]

        scored = sorted(
            zip(candidates, scores), key=lambda cs: cs[1], reverse=True
        )
        min_score = get_settings().rag_rerank_min_score
        # Without a score cutoff, top_k always passes and weakly related
        # chunks would suppress the rewrite-and-refuse path entirely.
        return [c for c, s in scored[:top_k] if s >= min_score]


@lru_cache
def get_reranker() -> Reranker:
    return Reranker()
