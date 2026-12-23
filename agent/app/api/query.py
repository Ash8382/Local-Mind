import json

from fastapi import APIRouter
from sse_starlette.sse import EventSourceResponse

from app.core.models import QueryRequest, QueryResponse
from app.core.security import RequireAuth
from app.rag.graph import _content_text, get_rag_graph

router = APIRouter(tags=["query"], dependencies=[RequireAuth])


@router.post("/query")
async def query(req: QueryRequest) -> QueryResponse:
    graph = get_rag_graph()
    result = await graph.ainvoke(
        {
            "workspace_id": req.workspace_id,
            "question": req.question,
            "history": [m.model_dump() for m in req.history],
            "rewrite_count": 0,
        }
    )
    return QueryResponse(
        answer=result["answer"],
        sources=result.get("sources", []),
        rewritten_query=result.get("rewritten_query"),
    )


@router.post("/query/stream")
async def query_stream(req: QueryRequest) -> EventSourceResponse:
    """SSE stream of the RAG run.

    Events:
      - status:  node transitions {"node": "..."}
      - token:   LLM answer tokens {"text": "..."}
      - sources: final citation list
      - done:    stream end
    """
    graph = get_rag_graph()
    initial = {
        "workspace_id": req.workspace_id,
        "question": req.question,
        "history": [m.model_dump() for m in req.history],
        "rewrite_count": 0,
    }

    async def events():
        final_state = {}
        try:
            async for event in graph.astream_events(initial, version="v2"):
                kind = event["event"]
                if kind == "on_chain_start" and event.get("name") not in (
                    "LangGraph",
                    "__start__",
                ):
                    yield {
                        "event": "status",
                        "data": json.dumps({"node": event["name"]}),
                    }
                elif kind == "on_chat_model_stream":
                    # Only answer-generation tokens belong in the stream;
                    # analyze/rewrite/validate calls would leak into the answer.
                    if event["metadata"].get("langgraph_node") != "generate_answer":
                        continue
                    chunk = event["data"]["chunk"]
                    text = _content_text(chunk.content)
                    if text:
                        yield {
                            "event": "token",
                            "data": json.dumps({"text": text}),
                        }
                elif kind == "on_chain_end":
                    final_state = event["data"].get("output") or final_state

            sources = final_state.get("sources", [])
            yield {
                "event": "sources",
                "data": json.dumps(
                    [s.model_dump(mode="json") for s in sources]
                ),
            }
            yield {"event": "done", "data": "{}"}
        except Exception as e:
            yield {"event": "error", "data": json.dumps({"message": str(e)})}

    return EventSourceResponse(events())
