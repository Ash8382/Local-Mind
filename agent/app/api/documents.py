import asyncio
import sys
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, HTTPException

from app.core.security import RequireAuth
from app.scanner.pipeline import indexing_manager
from app.store import vectorstore

router = APIRouter(prefix="/documents", tags=["documents"], dependencies=[RequireAuth])


@router.get("")
async def list_documents(
    workspace_id: UUID, status: str | None = None, limit: int = 100
) -> list[dict]:
    return await vectorstore.list_documents(workspace_id, status, limit)


@router.get("/{document_id}/chunks")
async def list_chunks(document_id: UUID) -> list[dict]:
    doc = await vectorstore.get_document(document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="document not found")
    return await vectorstore.list_document_chunks(document_id)


@router.post("/{document_id}/reindex", status_code=202)
async def reindex_document(document_id: UUID) -> dict:
    """Re-run indexing for one document, e.g. after a parse failure."""
    doc = await vectorstore.get_document(document_id)
    if doc is None or doc["folder_status"] != "active":
        raise HTTPException(status_code=404, detail="document not found")

    path = Path(doc["path"])
    if not path.is_file():
        raise HTTPException(status_code=410, detail="file no longer exists")

    await indexing_manager.index_file(doc["folder_id"], path)
    refreshed = await vectorstore.get_document(document_id)
    return {"status": refreshed["status"], "error_message": refreshed["error_message"]}


@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: UUID) -> None:
    """Remove a document and its chunks from the index."""
    if not await vectorstore.delete_document(document_id):
        raise HTTPException(status_code=404, detail="document not found")


@router.post("/{document_id}/open", status_code=204)
async def open_document(document_id: UUID) -> None:
    """Open the original file with the OS default app.

    Only files under a still-active registered folder may be opened — this
    keeps the endpoint from being an arbitrary local file launcher.
    """
    doc = await vectorstore.get_document(document_id)
    if doc is None or doc["folder_status"] != "active":
        raise HTTPException(status_code=404, detail="document not found")

    path = Path(doc["path"])
    if not path.is_file():
        raise HTTPException(status_code=410, detail="file no longer exists")

    if sys.platform == "darwin":
        cmd = ["open", str(path)]
    elif sys.platform.startswith("win"):
        cmd = ["cmd", "/c", "start", "", str(path)]
    else:
        cmd = ["xdg-open", str(path)]

    proc = await asyncio.create_subprocess_exec(*cmd)
    if await proc.wait() != 0:
        raise HTTPException(status_code=500, detail="failed to open file")
