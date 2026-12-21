import asyncio
from pathlib import Path
from uuid import uuid4

from app.scanner.watcher import FolderWatcher


def _watcher_with_folders() -> FolderWatcher:
    w = FolderWatcher()
    w._folders = {
        "/data/docs": uuid4(),
        "/data/docs/sub": uuid4(),
        "/other": uuid4(),
    }
    return w


def test_folder_for_longest_prefix():
    w = _watcher_with_folders()
    # A file inside the nested folder resolves to the deeper root.
    assert w._folder_for(Path("/data/docs/sub/a.txt")) == w._folders[
        "/data/docs/sub"
    ]
    assert w._folder_for(Path("/data/docs/b.txt")) == w._folders["/data/docs"]
    assert w._folder_for(Path("/other/c.txt")) == w._folders["/other"]


def test_folder_for_unrelated_path():
    w = _watcher_with_folders()
    assert w._folder_for(Path("/elsewhere/x.txt")) is None
    # Similar prefix but not a path boundary must not match.
    assert w._folder_for(Path("/data/docs-other/x.txt")) is None


def test_schedule_debounces_to_latest(tmp_path: Path):
    w = FolderWatcher()
    w._pending = {}
    path = str(tmp_path / "f.txt")
    w._schedule("modified", path)
    first_at = w._pending[path][1]
    w._schedule("modified", path)
    # Repeated events reset the deadline rather than queueing duplicates.
    assert len(w._pending) == 1
    assert w._pending[path][1] >= first_at


async def test_dispatch_deleted_calls_remove(monkeypatch, tmp_path: Path):
    w = FolderWatcher()
    folder_id = uuid4()
    w._folders = {str(tmp_path): folder_id}

    calls: list[tuple[str, Path]] = []

    async def fake_remove(fid, p):
        calls.append(("remove", p))

    async def fake_index(fid, p):
        calls.append(("index", p))

    monkeypatch.setattr(
        "app.scanner.watcher.indexing_manager.remove_file", fake_remove
    )
    monkeypatch.setattr(
        "app.scanner.watcher.indexing_manager.index_file", fake_index
    )

    f = tmp_path / "gone.txt"
    await w._dispatch(str(f), "deleted")
    await w._dispatch(str(f), "modified")

    assert calls == [("remove", f), ("index", f)]


def test_schedule_ignores_excluded(tmp_path: Path, monkeypatch):
    w = FolderWatcher()
    w._pending = {}
    hidden = tmp_path / ".git" / "config"
    w._schedule("modified", str(hidden))
    assert not w._pending
