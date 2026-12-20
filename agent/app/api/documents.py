from uuid import UUID

from fastapi import APIRouter

from app.core.security import RequireAuth
from app.store import vectorstore

router = APIRouter(prefix="/documents", tags=["documents"], dependencies=[RequireAuth])


@router.get("")
async def list_documents(
    workspace_id: UUID, status: str | None = None, limit: int = 100
) -> list[dict]:
    return await vectorstore.list_documents(workspace_id, status, limit)
