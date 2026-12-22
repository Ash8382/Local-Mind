from app.api import indexing


async def test_indexing_runs_returns_rows(monkeypatch):
    fake = [{"id": "r1", "status": "completed", "detail": {"files": 3}}]

    async def fake_list(limit):
        fake_list.called_with = limit
        return fake

    monkeypatch.setattr(indexing.vectorstore, "list_agent_runs", fake_list)

    assert await indexing.indexing_runs(limit=10) == fake
    assert fake_list.called_with == 10


async def test_indexing_runs_caps_limit(monkeypatch):
    async def fake_list(limit):
        fake_list.called_with = limit
        return []

    monkeypatch.setattr(indexing.vectorstore, "list_agent_runs", fake_list)

    await indexing.indexing_runs(limit=500)
    assert fake_list.called_with == 100
