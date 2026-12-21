import hashlib
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from app.config import get_settings
from app.core.models import FileEntry
from app.parsers import supported_extensions

_HASH_CHUNK = 1 << 20  # 1 MiB


def hash_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            block = f.read(_HASH_CHUNK)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def is_excluded(path: Path, exclude: set[str]) -> bool:
    parts = set(path.parts)
    if parts & exclude:
        return True
    if path.name.startswith("."):
        return True
    return any(p.name.startswith(".") for p in path.parents if p.name)


def scan_folder(root: Path) -> tuple[list[FileEntry], list[str]]:
    """Walk a folder and return indexable files plus skipped paths."""
    settings = get_settings()
    exclude = settings.scan_exclude_dirs
    exts = supported_extensions()

    entries: list[FileEntry] = []
    skipped: list[str] = []

    for path in root.rglob("*"):
        if not path.is_file() or path.is_symlink():
            continue
        if is_excluded(path, exclude):
            continue
        if path.suffix.lower() not in exts:
            skipped.append(str(path))
            continue
        try:
            stat = path.stat()
            entries.append(
                FileEntry(
                    path=str(path),
                    file_name=path.name,
                    extension=path.suffix.lower(),
                    size_bytes=stat.st_size,
                    content_hash=hash_file(path),
                    modified_at=datetime.fromtimestamp(
                        stat.st_mtime, tz=timezone.utc
                    ),
                )
            )
        except OSError:
            skipped.append(str(path))
    return entries, skipped


async def diff_against_index(folder_id: UUID, entries: list[FileEntry]) -> list[FileEntry]:
    """Return only files that are new or whose content hash changed."""
    from app.store.vectorstore import get_document_by_path

    changed = []
    for entry in entries:
        doc = await get_document_by_path(folder_id, entry.path)
        if (
            doc is None
            or doc["content_hash"] != entry.content_hash
            or doc["status"] in ("pending", "failed", "removed")
        ):
            changed.append(entry)
    return changed
