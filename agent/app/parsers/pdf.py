from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.core.models import ParsedPage
from app.parsers.base import ParseError, Parser, register


@register
class PdfParser(Parser):
    extensions = {".pdf"}

    def parse(self, path: Path) -> list[ParsedPage]:
        try:
            reader = PdfReader(str(path))
        except PdfReadError as e:
            raise ParseError(f"cannot read pdf: {e}") from e
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception as e:
                raise ParseError("encrypted pdf") from e

        pages = []
        for i, page in enumerate(reader.pages):
            text = (page.extract_text() or "").strip()
            if text:
                pages.append(ParsedPage(page_number=i + 1, text=text))
        if not pages:
            raise ParseError("no extractable text (scanned pdf?)")
        return pages
