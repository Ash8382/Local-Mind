from uuid import UUID

from fastapi import APIRouter

from app.core.models import IndexingStatus
from app.core.security import RequireAuth
from app.scanner.pipeline import indexing_manager
from app.store import vectorstore

router = APIRouter(prefix="/indexing", tags=["indexing"], dependencies=[RequireAuth])


@router.post("/start")
async def start_indexing(workspace_id: UUID) -> IndexingStatus:
    return await indexing_manager.start(workspace_id)


@router.get("/status")
async def indexing_status() -> IndexingStatus:
    return indexing_manager.get_status()


@router.get("/runs")
async def indexing_runs(limit: int = 20) -> list[dict]:
    """Recent indexer runs — status, timing and per-run detail."""
    return await vectorstore.list_agent_runs(min(limit, 100))
