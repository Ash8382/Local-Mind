import asyncio
import logging
import time
from pathlib import Path
from uuid import UUID

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from app.config import get_settings
from app.scanner.pipeline import indexing_manager
from app.scanner.scanner import is_excluded
from app.store import vectorstore

log = logging.getLogger(__name__)

_DEBOUNCE_SEC = 1.5


class _EventHandler(FileSystemEventHandler):
    """Watchdog callbacks run on the observer thread; hand them to the loop."""

    def __init__(self, watcher: "FolderWatcher") -> None:
        self._watcher = watcher

    def _fire(self, kind: str, path: str) -> None:
        loop = self._watcher._loop
        if loop is not None and loop.is_running():
            loop.call_soon_threadsafe(self._watcher._schedule, kind, path)

    def on_created(self, event):
        if not event.is_directory:
            self._fire("modified", event.src_path)

    def on_modified(self, event):
        if not event.is_directory:
            self._fire("modified", event.src_path)

    def on_deleted(self, event):
        if not event.is_directory:
            self._fire("deleted", event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            self._fire("deleted", event.src_path)
            self._fire("modified", event.dest_path)


class FolderWatcher:
    """Watches registered folders and re-indexes changed files.

    Events are debounced per path so editors that save by writing several
    times (or write-temp-then-rename) trigger at most one re-index.
    """

    def __init__(self) -> None:
        self._observer = Observer()
        self._watches: dict[str, object] = {}  # root path -> watch
        self._folders: dict[str, UUID] = {}    # root path -> folder_id
        self._pending: dict[str, tuple[str, float]] = {}
        self._loop: asyncio.AbstractEventLoop | None = None
        self._flush_task: asyncio.Task | None = None

    def start(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop
        self._observer.start()
        self._flush_task = loop.create_task(self._flush_loop())

    async def stop(self) -> None:
        self._observer.stop()
        self._observer.join(timeout=3)
        if self._flush_task:
            self._flush_task.cancel()

    async def sync_folders(self) -> None:
        """Reconcile watches with the active folders in the database."""
        folders = await vectorstore.list_folders()
        active = {f["path"]: f["id"] for f in folders}

        for path, folder_id in active.items():
            if path not in self._watches and Path(path).is_dir():
                self._watches[path] = self._observer.schedule(
                    _EventHandler(self), path, recursive=True
                )
                self._folders[path] = folder_id
                log.info("watching folder: %s", path)

        for path in set(self._watches) - set(active):
            self._observer.unschedule(self._watches.pop(path))
            self._folders.pop(path, None)
            log.info("stopped watching: %s", path)

    def _schedule(self, kind: str, path: str) -> None:
        settings = get_settings()
        if is_excluded(Path(path), settings.scan_exclude_dirs):
            return
        self._pending[path] = (kind, time.monotonic() + _DEBOUNCE_SEC)

    async def _flush_loop(self) -> None:
        while True:
            await asyncio.sleep(0.5)
            now = time.monotonic()
            ready = [
                (p, k) for p, (k, at) in self._pending.items() if at <= now
            ]
            for path, kind in ready:
                self._pending.pop(path, None)
                try:
                    await self._dispatch(path, kind)
                except Exception:
                    log.exception("watch dispatch failed: %s", path)

    async def _dispatch(self, path: str, kind: str) -> None:
        p = Path(path)
        folder_id = self._folder_for(p)
        if folder_id is None:
            return
        if kind == "deleted":
            await indexing_manager.remove_file(folder_id, p)
            log.info("removed from index: %s", p)
        else:
            await indexing_manager.index_file(folder_id, p)

    def _folder_for(self, path: Path) -> UUID | None:
        """Longest-prefix match so nested registered folders resolve correctly."""
        best: str | None = None
        for root in self._folders:
            if root == str(path) or str(path).startswith(root + "/"):
                if best is None or len(root) > len(best):
                    best = root
        return self._folders.get(best) if best else None


folder_watcher = FolderWatcher()
