from uuid import uuid4

import pytest

from app.core.models import SourceChunk
from app.embeddings.reranker import Reranker


def _chunk(content: str, score: float = 0.5) -> SourceChunk:
    return SourceChunk(
        chunk_id=uuid4(),
        document_id=uuid4(),
        file_name="f.md",
        path="/tmp/f.md",
        page_number=None,
        chunk_index=0,
        content=content,
        score=score,
    )


async def test_rerank_empty_candidates():
    r = Reranker()
    assert await r.rerank("q", [], top_k=3) == []


async def test_rerank_orders_by_model_score(monkeypatch):
    r = Reranker()
    candidates = [_chunk("low"), _chunk("high"), _chunk("mid")]

    class FakeModel:
        def predict(self, pairs):
            # Second candidate ranks highest.
            return [0.1, 0.9, 0.5]

    monkeypatch.setattr(r, "_load", lambda: FakeModel())
    ranked = await r.rerank("q", candidates, top_k=2)
    assert [c.content for c in ranked] == ["high", "mid"]


async def test_rerank_drops_chunks_below_min_score(monkeypatch):
    r = Reranker()
    candidates = [_chunk("relevant"), _chunk("noise")]

    class FakeModel:
        def predict(self, pairs):
            # Noise chunk scores below the 0.25 min-score cutoff.
            return [0.99, 0.01]

    monkeypatch.setattr(r, "_load", lambda: FakeModel())
    ranked = await r.rerank("q", candidates, top_k=5)
    assert [c.content for c in ranked] == ["relevant"]


async def test_rerank_falls_back_to_vector_order_on_failure(monkeypatch):
    r = Reranker()
    candidates = [_chunk("a", 0.9), _chunk("b", 0.8), _chunk("c", 0.7)]

    def boom():
        raise RuntimeError("model unavailable")

    monkeypatch.setattr(r, "_load", boom)
    ranked = await r.rerank("q", candidates, top_k=2)
    # Keeps original (vector) order, truncated to top_k.
    assert [c.content for c in ranked] == ["a", "b"]
