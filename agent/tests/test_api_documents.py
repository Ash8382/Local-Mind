from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api import documents


async def test_delete_document_removes_row(monkeypatch):
    doc_id = uuid4()

    async def fake_delete(did):
        assert did == doc_id
        return True

    monkeypatch.setattr(documents.vectorstore, "delete_document", fake_delete)
    assert await documents.delete_document(doc_id) is None


async def test_list_chunks_returns_ordered_chunks(monkeypatch):
    doc_id = uuid4()
    fake_doc = {"id": doc_id, "path": "/tmp/a.md"}
    fake_chunks = [
        {"id": uuid4(), "chunk_index": 0, "page_number": 1, "content": "a"},
        {"id": uuid4(), "chunk_index": 1, "page_number": 1, "content": "b"},
    ]

    async def fake_get(did):
        return fake_doc

    async def fake_list(did):
        assert did == doc_id
        return fake_chunks

    monkeypatch.setattr(documents.vectorstore, "get_document", fake_get)
    monkeypatch.setattr(
        documents.vectorstore, "list_document_chunks", fake_list
    )
    assert await documents.list_chunks(doc_id) == fake_chunks


async def test_list_chunks_missing_doc_raises_404(monkeypatch):
    async def fake_get(did):
        return None

    monkeypatch.setattr(documents.vectorstore, "get_document", fake_get)
    with pytest.raises(HTTPException) as exc:
        await documents.list_chunks(uuid4())
    assert exc.value.status_code == 404


async def test_reindex_runs_pipeline_and_returns_status(monkeypatch, tmp_path):
    doc_id = uuid4()
    folder_id = uuid4()
    target = tmp_path / "note.md"
    target.write_text("hi")
    calls = []

    async def fake_get(did):
        return {
            "id": doc_id,
            "folder_id": folder_id,
            "folder_status": "active",
            "path": str(target),
            "status": "indexed",
            "error_message": None,
        }

    async def fake_index(fid, p):
        calls.append((fid, p))

    monkeypatch.setattr(documents.vectorstore, "get_document", fake_get)
    monkeypatch.setattr(
        documents.indexing_manager, "index_file", fake_index
    )
    result = await documents.reindex_document(doc_id)
    assert calls == [(folder_id, target)]
    assert result["status"] == "indexed"


async def test_reindex_missing_file_raises_410(monkeypatch):
    doc_id = uuid4()

    async def fake_get(did):
        return {
            "id": doc_id,
            "folder_id": uuid4(),
            "folder_status": "active",
            "path": "/nonexistent/x.md",
        }

    monkeypatch.setattr(documents.vectorstore, "get_document", fake_get)
    with pytest.raises(HTTPException) as exc:
        await documents.reindex_document(doc_id)
    assert exc.value.status_code == 410


async def test_reindex_revoked_folder_raises_404(monkeypatch):
    async def fake_get(did):
        return {"folder_status": "revoked", "path": "/tmp/a.md"}

    monkeypatch.setattr(documents.vectorstore, "get_document", fake_get)
    with pytest.raises(HTTPException) as exc:
        await documents.reindex_document(uuid4())
    assert exc.value.status_code == 404


async def test_delete_document_missing_raises_404(monkeypatch):
    async def fake_delete(did):
        return False

    monkeypatch.setattr(documents.vectorstore, "delete_document", fake_delete)
    with pytest.raises(HTTPException) as exc:
        await documents.delete_document(uuid4())
    assert exc.value.status_code == 404
