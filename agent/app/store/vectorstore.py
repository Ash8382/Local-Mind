import json
from uuid import UUID

from app.chunking.chunker import Chunk
from app.core.models import FileEntry, SourceChunk
from app.store.db import get_pool


def _to_vector_literal(vec: list[float]) -> str:
    return "[" + ",".join(f"{v:.6f}" for v in vec) + "]"


async def upsert_folder(workspace_id: UUID, path: str) -> UUID:
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO indexed_folders (workspace_id, path)
            VALUES ($1, $2)
            ON CONFLICT (workspace_id, path)
            DO UPDATE SET status = 'active'
            RETURNING id
            """,
            workspace_id,
            path,
        )
        return row["id"]


async def list_folders(workspace_id: UUID | None = None) -> list[dict]:
    pool = await get_pool()
    async with pool.acquire() as conn:
        if workspace_id:
            rows = await conn.fetch(
                "SELECT * FROM indexed_folders WHERE workspace_id = $1 AND status = 'active'",
                workspace_id,
            )
        else:
            rows = await conn.fetch(
                "SELECT * FROM indexed_folders WHERE status = 'active'"
            )
        return [dict(r) for r in rows]


async def revoke_folder(folder_id: UUID) -> None:
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE indexed_folders SET status = 'revoked' WHERE id = $1", folder_id
        )


async def list_agent_runs(limit: int = 20) -> list[dict]:
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT id, agent, status, detail, started_at, finished_at
            FROM agent_runs
            ORDER BY started_at DESC
            LIMIT $1
            """,
            limit,
        )
        return [dict(r) for r in rows]


async def list_document_chunks(document_id: UUID) -> list[dict]:
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT id, chunk_index, page_number, content
            FROM document_chunks
            WHERE document_id = $1
            ORDER BY chunk_index
            """,
            document_id,
        )
        return [dict(r) for r in rows]


async def delete_document(document_id: UUID) -> bool:
    """Delete a document row; its chunks cascade from the schema FK."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        result = await conn.execute(
            "DELETE FROM documents WHERE id = $1", document_id
        )
        return result.endswith("1")


async def get_document(document_id: UUID) -> dict | None:
    """Document row joined with its folder status for permission checks."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT d.*, f.status AS folder_status
            FROM documents d
            JOIN indexed_folders f ON f.id = d.folder_id
            WHERE d.id = $1
            """,
            document_id,
        )
        return dict(row) if row else None


async def get_document_by_path(folder_id: UUID, path: str) -> dict | None:
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT * FROM documents WHERE folder_id = $1 AND path = $2",
            folder_id,
            path,
        )
        return dict(row) if row else None


async def upsert_document(folder_id: UUID, entry: FileEntry, status: str) -> UUID:
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO documents
                (folder_id, path, file_name, extension, size_bytes,
                 content_hash, modified_at, status, updated_at)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8, now())
            ON CONFLICT (folder_id, path)
            DO UPDATE SET content_hash = $6, size_bytes = $5,
                          modified_at = $7, status = $8,
                          error_message = NULL, updated_at = now()
            RETURNING id
            """,
            folder_id,
            entry.path,
            entry.file_name,
            entry.extension,
            entry.size_bytes,
            entry.content_hash,
            entry.modified_at,
            status,
        )
        return row["id"]


async def set_document_status(
    document_id: UUID, status: str, error: str | None = None
) -> None:
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE documents SET status = $2, error_message = $3, "
            "updated_at = now() WHERE id = $1",
            document_id,
            status,
            error,
        )


async def replace_chunks(
    document_id: UUID, chunks: list[Chunk], embeddings: list[list[float]]
) -> None:
    pool = await get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute(
                "DELETE FROM document_chunks WHERE document_id = $1", document_id
            )
            await conn.executemany(
                """
                INSERT INTO document_chunks
                    (document_id, chunk_index, content, page_number,
                     char_start, char_end, metadata, embedding)
                VALUES ($1,$2,$3,$4,$5,$6,$7::jsonb,$8::vector)
                """,
                [
                    (
                        document_id,
                        c.chunk_index,
                        c.content,
                        c.page_number,
                        c.char_start,
                        c.char_end,
                        json.dumps(c.metadata),
                        _to_vector_literal(e),
                    )
                    for c, e in zip(chunks, embeddings)
                ],
            )


async def delete_chunks(document_id: UUID) -> None:
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            "DELETE FROM document_chunks WHERE document_id = $1", document_id
        )


async def purge_folder(folder_id: UUID) -> None:
    """Hard-delete a folder's documents (chunks cascade) and the folder row."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute(
                "DELETE FROM documents WHERE folder_id = $1", folder_id
            )
            await conn.execute(
                "DELETE FROM indexed_folders WHERE id = $1", folder_id
            )


async def mark_missing_documents(folder_id: UUID, seen_paths: set[str]) -> int:
    """Mark DB documents under folder_id that were not seen on disk as removed."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        result = await conn.execute(
            """
            UPDATE documents SET status = 'removed', updated_at = now()
            WHERE folder_id = $1 AND status != 'removed' AND path <> ALL($2::text[])
            """,
            folder_id,
            list(seen_paths),
        )
        return int(result.split()[-1])


async def search_similar(
    workspace_id: UUID, query_embedding: list[float], limit: int
) -> list[SourceChunk]:
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT c.id            AS chunk_id,
                   c.document_id   AS document_id,
                   d.file_name     AS file_name,
                   d.path          AS path,
                   c.page_number   AS page_number,
                   c.chunk_index   AS chunk_index,
                   c.content       AS content,
                   1 - (c.embedding <=> $1::vector) AS score
            FROM document_chunks c
            JOIN documents d        ON d.id = c.document_id
            JOIN indexed_folders f  ON f.id = d.folder_id
            WHERE f.workspace_id = $2
              AND f.status = 'active'
              AND d.status = 'indexed'
            ORDER BY c.embedding <=> $1::vector
            LIMIT $3
            """,
            _to_vector_literal(query_embedding),
            workspace_id,
            limit,
        )
        return [SourceChunk(**dict(r)) for r in rows]


async def list_documents(
    workspace_id: UUID, status: str | None = None, limit: int = 100
) -> list[dict]:
    pool = await get_pool()
    async with pool.acquire() as conn:
        if status:
            rows = await conn.fetch(
                """
                SELECT d.* FROM documents d
                JOIN indexed_folders f ON f.id = d.folder_id
                WHERE f.workspace_id = $1 AND d.status = $2
                ORDER BY d.updated_at DESC LIMIT $3
                """,
                workspace_id,
                status,
                limit,
            )
        else:
            rows = await conn.fetch(
                """
                SELECT d.* FROM documents d
                JOIN indexed_folders f ON f.id = d.folder_id
                WHERE f.workspace_id = $1
                ORDER BY d.updated_at DESC LIMIT $2
                """,
                workspace_id,
                limit,
            )
        return [dict(r) for r in rows]
