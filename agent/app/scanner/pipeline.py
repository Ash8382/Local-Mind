import asyncio
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from app.chunking.chunker import chunk_pages
from app.config import get_settings
from app.core.models import IndexingStatus
from app.embeddings.embedder import get_embedder
from app.parsers import ParseError, get_parser
from app.scanner.scanner import diff_against_index, scan_folder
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

    async def _index_file(self, document_id: UUID, path: Path) -> None:
        settings = get_settings()

        self.status.current_stage = "parse"
        parser = get_parser(path.suffix)
        if parser is None:
            raise ParseError(f"unsupported extension: {path.suffix}")
        pages = await asyncio.to_thread(parser.parse, path)

        self.status.current_stage = "chunk"
        chunks = chunk_pages(pages, settings.chunk_size, settings.chunk_overlap)
        if not chunks:
            raise ParseError("no content after chunking")

        self.status.current_stage = "embed"
        embedder = get_embedder()
        embeddings: list[list[float]] = []
        for i in range(0, len(chunks), _EMBED_BATCH):
            batch = [c.content for c in chunks[i : i + _EMBED_BATCH]]
            embeddings.extend(await embedder.embed_passages(batch))

        self.status.current_stage = "store"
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
