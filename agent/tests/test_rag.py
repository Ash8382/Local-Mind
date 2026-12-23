from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.models import HistoryMessage, QueryRequest, SourceChunk
from app.rag.graph import (
    _content_text,
    _format_history,
    _text,
    build_context,
    has_enough_context,
)


def _chunk(content: str, page: int | None = None) -> SourceChunk:
    return SourceChunk(
        chunk_id=uuid4(),
        document_id=uuid4(),
        file_name="doc.md",
        path="/tmp/doc.md",
        page_number=page,
        chunk_index=0,
        content=content,
        score=0.9,
    )


def test_format_history_empty():
    assert _format_history(None) == "(none)"
    assert _format_history([]) == "(none)"


def test_format_history_truncates_and_limits():
    history = [
        {"role": "user", "content": "x" * 400},
        {"role": "assistant", "content": "ok"},
    ]
    out = _format_history(history)
    assert "user: " + "x" * 300 in out
    assert "x" * 301 not in out
    assert "assistant: ok" in out


def test_text_handles_string_and_blocks():
    assert _text(SimpleNamespace(content="plain")) == "plain"
    resp = SimpleNamespace(
        content=[{"type": "text", "text": "a"}, {"text": "b"}]
    )
    assert _text(resp) == "ab"


def test_content_text_stream_chunk_shapes():
    # Gemini stream chunks carry block lists; plain strings pass through.
    assert _content_text("tok") == "tok"
    assert _content_text([{"type": "text", "text": "to"}, {"text": "ken"}]) == "token"


def test_build_context_numbers_sources():
    chunks = [_chunk("first", page=2), _chunk("second")]
    out = build_context({"reranked": chunks})
    assert out["context"].startswith("[1] (doc.md, p.2)")
    assert "[2] (doc.md, doc.md)" in out["context"]


def test_has_enough_context_branches(monkeypatch):
    from app.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "rag_max_rewrites", 1)
    assert has_enough_context({"reranked": [_chunk("x")]}) == "build_context"
    assert (
        has_enough_context({"reranked": [], "rewrite_count": 0})
        == "rewrite_query"
    )
    # Out of rewrites still proceeds so the LLM can answer "unknown".
    assert (
        has_enough_context({"reranked": [], "rewrite_count": 1})
        == "build_context"
    )


def test_query_request_accepts_history():
    req = QueryRequest(
        workspace_id=uuid4(),
        question="그 문서에서 뭐라고 해?",
        history=[
            {"role": "user", "content": "auth token?"},
            {"role": "assistant", "content": "JWT, 15min."},
        ],
    )
    assert len(req.history) == 2
    assert req.history[0].role == "user"


def test_query_request_history_defaults_empty():
    req = QueryRequest(workspace_id=uuid4(), question="q")
    assert req.history == []
