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


async def test_delete_document_missing_raises_404(monkeypatch):
    async def fake_delete(did):
        return False

    monkeypatch.setattr(documents.vectorstore, "delete_document", fake_delete)
    with pytest.raises(HTTPException) as exc:
        await documents.delete_document(uuid4())
    assert exc.value.status_code == 404
