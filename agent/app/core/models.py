from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentStatus(str, Enum):
    pending = "pending"
    indexed = "indexed"
    failed = "failed"
    removed = "removed"


class FolderRegisterRequest(BaseModel):
    workspace_id: UUID
    path: str


class FolderResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    path: str
    status: str
    created_at: datetime


class FileEntry(BaseModel):
    path: str
    file_name: str
    extension: str
    size_bytes: int
    content_hash: str
    modified_at: datetime | None


class ParsedPage(BaseModel):
    """Text extracted from one page/section of a document."""

    page_number: int | None
    text: str


class IndexingStatus(BaseModel):
    state: str = "idle"  # idle | running | completed | failed
    total_files: int = 0
    processed_files: int = 0
    failed_files: int = 0
    skipped_files: int = 0
    current_file: str | None = None
    current_stage: str | None = None  # scan | parse | chunk | embed | store
    started_at: datetime | None = None
    finished_at: datetime | None = None


class SourceChunk(BaseModel):
    chunk_id: UUID
    document_id: UUID
    file_name: str
    path: str
    page_number: int | None
    chunk_index: int
    content: str
    score: float


class HistoryMessage(BaseModel):
    role: str  # user | assistant
    content: str


class QueryRequest(BaseModel):
    workspace_id: UUID
    question: str
    conversation_id: UUID | None = None
    history: list[HistoryMessage] = []


class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceChunk] = Field(default_factory=list)
    rewritten_query: str | None = None
