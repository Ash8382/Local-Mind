from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, HTTPException

from app.core.models import FolderRegisterRequest
from app.core.security import RequireAuth
from app.store import vectorstore

router = APIRouter(prefix="/folders", tags=["folders"], dependencies=[RequireAuth])


@router.get("")
async def list_folders(workspace_id: UUID) -> list[dict]:
    return await vectorstore.list_folders(workspace_id)


@router.post("", status_code=201)
async def register_folder(req: FolderRegisterRequest) -> dict:
    path = Path(req.path).expanduser().resolve()
    if not path.is_dir():
        raise HTTPException(status_code=400, detail=f"not a directory: {path}")
    folder_id = await vectorstore.upsert_folder(req.workspace_id, str(path))
    return {"id": str(folder_id), "path": str(path)}


@router.delete("/{folder_id}", status_code=204)
async def revoke_folder(folder_id: UUID) -> None:
    await vectorstore.revoke_folder(folder_id)
