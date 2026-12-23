from typing import TypedDict
from uuid import UUID

from langchain_core.messages import HumanMessage
from langgraph.graph import END, START, StateGraph

from app.config import get_settings
from app.core.models import SourceChunk
from app.embeddings.embedder import get_embedder
from app.rag.llm import get_llm
from app.rag.prompts import (
    ANALYZE_PROMPT,
    ANSWER_PROMPT,
    REWRITE_PROMPT,
    VALIDATE_PROMPT,
)
from app.store import vectorstore


def _content_text(content) -> str:
    """ChatModel content may be str or a list of content blocks."""
    if isinstance(content, str):
        return content
    return "".join(
        part.get("text", "") if isinstance(part, dict) else getattr(part, "text", "")
        for part in content
    )


def _text(resp) -> str:
    """ChatModel responses may be str or a list of content blocks."""
    return _content_text(resp.content)


class RagState(TypedDict, total=False):
    workspace_id: UUID
    question: str
    history: list[dict]
    query: str
    rewritten_query: str | None
    rewrite_count: int
    candidates: list[SourceChunk]
    reranked: list[SourceChunk]
    context: str
    answer: str
    sources: list[SourceChunk]


def _format_history(history: list[dict] | None, limit: int = 6) -> str:
    if not history:
        return "(none)"
    return "\n".join(
        f"{m['role']}: {m['content'][:300]}" for m in history[-limit:]
    )


async def analyze_query(state: RagState) -> RagState:
    llm = get_llm()
    prompt = ANALYZE_PROMPT.format(
        question=state["question"],
        history=_format_history(state.get("history")),
    )
    resp = await llm.ainvoke([HumanMessage(content=prompt)])
    return {"query": _text(resp).strip() or state["question"]}


async def embed_and_search(state: RagState) -> RagState:
    embedder = get_embedder()
    settings = get_settings()
    vector = await embedder.embed_query(state["query"])
    candidates = await vectorstore.search_similar(
        state["workspace_id"], vector, settings.rag_fetch_k
    )
    return {"candidates": candidates}


async def rerank(state: RagState) -> RagState:
    """Cross-encoder rerank of vector-search candidates.

    Falls back to the cosine-score threshold when the reranker is disabled.
    """
    settings = get_settings()
    if settings.rag_use_reranker and settings.reranker_model:
        from app.embeddings.reranker import get_reranker

        ranked = await get_reranker().rerank(
            state["query"], state["candidates"], settings.rag_top_k
        )
    else:
        ranked = [
            c
            for c in state["candidates"]
            if c.score >= settings.rag_rerank_min_score
        ][: settings.rag_top_k]
    return {"reranked": ranked}


def has_enough_context(state: RagState) -> str:
    settings = get_settings()
    if state["reranked"]:
        return "build_context"
    if state["rewrite_count"] < settings.rag_max_rewrites:
        return "rewrite_query"
    return "build_context"  # proceed anyway; the LLM will say it doesn't know


async def rewrite_query(state: RagState) -> RagState:
    llm = get_llm()
    prompt = REWRITE_PROMPT.format(
        question=state["question"], previous_query=state["query"]
    )
    resp = await llm.ainvoke([HumanMessage(content=prompt)])
    new_query = _text(resp).strip() or state["query"]
    return {
        "query": new_query,
        "rewritten_query": new_query,
        "rewrite_count": state["rewrite_count"] + 1,
    }


def build_context(state: RagState) -> RagState:
    parts = []
    for i, c in enumerate(state["reranked"], start=1):
        loc = f"p.{c.page_number}" if c.page_number else c.file_name
        parts.append(f"[{i}] ({c.file_name}, {loc})\n{c.content}")
    return {"context": "\n\n".join(parts)}


async def generate_answer(state: RagState) -> RagState:
    llm = get_llm()
    prompt = ANSWER_PROMPT.format(
        context=state["context"] or "(no relevant documents found)",
        question=state["question"],
    )
    resp = await llm.ainvoke([HumanMessage(content=prompt)])
    return {"answer": _text(resp)}


async def validate_citations(state: RagState) -> RagState:
    if not state["reranked"]:
        return {"sources": []}
    llm = get_llm()
    prompt = VALIDATE_PROMPT.format(
        answer=state["answer"], context=state["context"]
    )
    resp = await llm.ainvoke([HumanMessage(content=prompt)])
    try:
        keep = {
            int(n.strip()) - 1
            for n in _text(resp).strip().split(",")
            if n.strip().isdigit()
        }
    except ValueError:
        keep = set(range(len(state["reranked"])))
    if not keep:
        keep = set(range(len(state["reranked"])))
    sources = [c for i, c in enumerate(state["reranked"]) if i in keep]
    return {"sources": sources}


def build_graph():
    graph = StateGraph(RagState)
    graph.add_node("analyze_query", analyze_query)
    graph.add_node("embed_and_search", embed_and_search)
    graph.add_node("rerank", rerank)
    graph.add_node("rewrite_query", rewrite_query)
    graph.add_node("build_context", build_context)
    graph.add_node("generate_answer", generate_answer)
    graph.add_node("validate_citations", validate_citations)

    graph.add_edge(START, "analyze_query")
    graph.add_edge("analyze_query", "embed_and_search")
    graph.add_edge("embed_and_search", "rerank")
    graph.add_conditional_edges(
        "rerank",
        has_enough_context,
        {"build_context": "build_context", "rewrite_query": "rewrite_query"},
    )
    graph.add_edge("rewrite_query", "embed_and_search")
    graph.add_edge("build_context", "generate_answer")
    graph.add_edge("generate_answer", "validate_citations")
    graph.add_edge("validate_citations", END)
    return graph.compile()


_rag_graph = None


def get_rag_graph():
    global _rag_graph
    if _rag_graph is None:
        _rag_graph = build_graph()
    return _rag_graph
