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


async def test_delete_document_missing_raises_404(monkeypatch):
    async def fake_delete(did):
        return False

    monkeypatch.setattr(documents.vectorstore, "delete_document", fake_delete)
    with pytest.raises(HTTPException) as exc:
        await documents.delete_document(uuid4())
    assert exc.value.status_code == 404
