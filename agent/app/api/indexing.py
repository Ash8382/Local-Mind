from uuid import UUID

from fastapi import APIRouter

from app.core.models import IndexingStatus
from app.core.security import RequireAuth
from app.scanner.pipeline import indexing_manager

router = APIRouter(prefix="/indexing", tags=["indexing"], dependencies=[RequireAuth])


@router.post("/start")
async def start_indexing(workspace_id: UUID) -> IndexingStatus:
    return await indexing_manager.start(workspace_id)


@router.get("/status")
async def indexing_status() -> IndexingStatus:
    return indexing_manager.get_status()
