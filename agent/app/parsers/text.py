from pathlib import Path

from app.core.models import ParsedPage
from app.parsers.base import ParseError, Parser, register

_ENCODINGS = ("utf-8", "utf-8-sig", "cp949", "latin-1")


def _read_text(path: Path) -> str:
    raw = path.read_bytes()
    for enc in _ENCODINGS:
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ParseError("cannot decode file")


@register
class TextParser(Parser):
    extensions = {".txt", ".md", ".markdown", ".rst", ".log", ".csv"}

    def parse(self, path: Path) -> list[ParsedPage]:
        text = _read_text(path)
        if not text.strip():
            raise ParseError("empty file")
        return [ParsedPage(page_number=None, text=text)]
