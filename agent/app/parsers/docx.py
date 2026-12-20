from pathlib import Path

import docx

from app.core.models import ParsedPage
from app.parsers.base import ParseError, Parser, register


@register
class DocxParser(Parser):
    extensions = {".docx"}

    def parse(self, path: Path) -> list[ParsedPage]:
        try:
            doc = docx.Document(str(path))
        except Exception as e:
            raise ParseError(f"cannot read docx: {e}") from e

        text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
                if row_text:
                    text += "\n" + row_text

        if not text.strip():
            raise ParseError("empty document")
        return [ParsedPage(page_number=None, text=text)]
