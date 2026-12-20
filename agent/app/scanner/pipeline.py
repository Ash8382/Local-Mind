import asyncio
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from app.chunking.chunker import chunk_pages
from app.config import get_settings
from app.core.models import FileEntry, IndexingStatus
from app.embeddings.embedder import get_embedder
from app.parsers import ParseError, get_parser, supported_extensions
from app.scanner.scanner import diff_against_index, hash_file, scan_folder
from app.store import vectorstore
from app.store.db import get_pool

_EMBED_BATCH = 32


class IndexingManager:
    """Runs folder indexing as a background asyncio task with live status."""

    def __init__(self) -> None:
        self.status = IndexingStatus()
        self._task: asyncio.Task | None = None

    def is_running(self) -> bool:
        return self._task is not None and not self._task.done()

    async def start(self, workspace_id: UUID) -> IndexingStatus:
        if self.is_running():
            return self.status
        self.status = IndexingStatus(
            state="running", started_at=datetime.now(tz=timezone.utc)
        )
        self._task = asyncio.create_task(self._run(workspace_id))
        return self.status

    def get_status(self) -> IndexingStatus:
        return self.status

    async def _run(self, workspace_id: UUID) -> None:
        pool = await get_pool()
        run_id = await self._open_run(pool)
        try:
            folders = await vectorstore.list_folders(workspace_id)
            for folder in folders:
                await self._index_folder(folder["id"], Path(folder["path"]))
            self.status.state = "completed"
            await self._close_run(pool, run_id, "completed")
        except Exception as e:
            self.status.state = "failed"
            await self._close_run(pool, run_id, "failed", {"error": str(e)})
        finally:
            self.status.finished_at = datetime.now(tz=timezone.utc)
            self.status.current_file = None
            self.status.current_stage = None

    async def _index_folder(self, folder_id: UUID, root: Path) -> None:
        if not root.exists():
            return

        self.status.current_stage = "scan"
        entries, skipped = await asyncio.to_thread(scan_folder, root)
        self.status.skipped_files += len(skipped)

        changed = await diff_against_index(folder_id, entries)
        self.status.total_files += len(changed)
        seen = {e.path for e in entries}
        await vectorstore.mark_missing_documents(folder_id, seen)

        for entry in changed:
            self.status.current_file = entry.file_name
            doc_id = await vectorstore.upsert_document(folder_id, entry, "pending")
            try:
                await self._index_file(doc_id, Path(entry.path))
                await vectorstore.set_document_status(doc_id, "indexed")
                self.status.processed_files += 1
            except (ParseError, OSError) as e:
                await vectorstore.set_document_status(doc_id, "failed", str(e))
                self.status.failed_files += 1

    async def index_file(self, folder_id: UUID, path: Path) -> None:
        """Index or re-index one file. Called by the folder watcher on
        create/modify events; skips unchanged and unsupported files."""
        if path.suffix.lower() not in supported_extensions() or not path.is_file():
            return
        try:
            stat = path.stat()
            entry = FileEntry(
                path=str(path),
                file_name=path.name,
                extension=path.suffix.lower(),
                size_bytes=stat.st_size,
                content_hash=await asyncio.to_thread(hash_file, path),
                modified_at=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc),
            )
        except OSError:
            return

        doc = await vectorstore.get_document_by_path(folder_id, entry.path)
        if (
            doc
            and doc["content_hash"] == entry.content_hash
            and doc["status"] == "indexed"
        ):
            return

        doc_id = await vectorstore.upsert_document(folder_id, entry, "pending")
        try:
            await self._process_file(doc_id, path)
            await vectorstore.set_document_status(doc_id, "indexed")
        except (ParseError, OSError) as e:
            await vectorstore.set_document_status(doc_id, "failed", str(e))

    async def remove_file(self, folder_id: UUID, path: Path) -> None:
        """Drop a file's chunks and mark it removed after a delete event."""
        doc = await vectorstore.get_document_by_path(folder_id, str(path))
        if doc:
            await vectorstore.delete_chunks(doc["id"])
            await vectorstore.set_document_status(doc["id"], "removed")

    async def _index_file(self, document_id: UUID, path: Path) -> None:
        await self._process_file(document_id, path, self.status)

    async def _process_file(
        self,
        document_id: UUID,
        path: Path,
        status: IndexingStatus | None = None,
    ) -> None:
        """parse → chunk → embed → store for one file. Progress stages are
        only reported when a bulk-run status object is passed in."""
        settings = get_settings()

        def stage(name: str) -> None:
            if status is not None:
                status.current_stage = name

        stage("parse")
        parser = get_parser(path.suffix)
        if parser is None:
            raise ParseError(f"unsupported extension: {path.suffix}")
        pages = await asyncio.to_thread(parser.parse, path)

        stage("chunk")
        chunks = chunk_pages(pages, settings.chunk_size, settings.chunk_overlap)
        if not chunks:
            raise ParseError("no content after chunking")

        stage("embed")
        embedder = get_embedder()
        embeddings: list[list[float]] = []
        for i in range(0, len(chunks), _EMBED_BATCH):
            batch = [c.content for c in chunks[i : i + _EMBED_BATCH]]
            embeddings.extend(await embedder.embed_passages(batch))

        stage("store")
        await vectorstore.replace_chunks(document_id, chunks, embeddings)

    @staticmethod
    async def _open_run(pool) -> UUID:
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                "INSERT INTO agent_runs (agent, status) VALUES ('indexer', 'running') RETURNING id"
            )
            return row["id"]

    @staticmethod
    async def _close_run(pool, run_id: UUID, status: str, detail: dict | None = None) -> None:
        import json

        async with pool.acquire() as conn:
            await conn.execute(
                "UPDATE agent_runs SET status = $2, detail = $3::jsonb, finished_at = now() WHERE id = $1",
                run_id,
                status,
                json.dumps(detail or {}),
            )


indexing_manager = IndexingManager()
