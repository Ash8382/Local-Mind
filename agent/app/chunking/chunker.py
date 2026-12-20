from dataclasses import dataclass, field

from app.core.models import ParsedPage

_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]


@dataclass
class Chunk:
    content: str
    chunk_index: int
    page_number: int | None
    char_start: int
    char_end: int
    metadata: dict = field(default_factory=dict)


def _split_text(text: str, size: int, overlap: int) -> list[tuple[int, int]]:
    """Return (start, end) offsets, splitting on natural boundaries first."""
    if len(text) <= size:
        return [(0, len(text))] if text else []

    spans: list[tuple[int, int]] = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + size, n)
        if end < n:
            # walk back to the best separator inside the window
            for sep in _SEPARATORS:
                idx = text.rfind(sep, start + size // 2, end)
                if idx != -1:
                    end = idx + len(sep)
                    break
        spans.append((start, end))
        if end >= n:
            break
        start = max(end - overlap, start + 1)
    return spans


def chunk_pages(
    pages: list[ParsedPage], chunk_size: int = 900, overlap: int = 150
) -> list[Chunk]:
    chunks: list[Chunk] = []
    idx = 0
    for page in pages:
        for start, end in _split_text(page.text, chunk_size, overlap):
            content = page.text[start:end].strip()
            if not content:
                continue
            chunks.append(
                Chunk(
                    content=content,
                    chunk_index=idx,
                    page_number=page.page_number,
                    char_start=start,
                    char_end=end,
                )
            )
            idx += 1
    return chunks
