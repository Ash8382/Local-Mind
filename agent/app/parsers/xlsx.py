from pathlib import Path

from openpyxl import load_workbook

from app.core.models import ParsedPage
from app.parsers.base import ParseError, Parser, register


@register
class XlsxParser(Parser):
    extensions = {".xlsx"}

    def parse(self, path: Path) -> list[ParsedPage]:
        try:
            wb = load_workbook(str(path), read_only=True, data_only=True)
        except Exception as e:
            raise ParseError(f"cannot read xlsx: {e}") from e

        pages = []
        for i, sheet in enumerate(wb.worksheets):
            rows = []
            for row in sheet.iter_rows(values_only=True):
                cells = [str(c) for c in row if c is not None]
                if cells:
                    rows.append(" | ".join(cells))
            if rows:
                text = f"[Sheet: {sheet.title}]\n" + "\n".join(rows)
                pages.append(ParsedPage(page_number=i + 1, text=text))
        wb.close()

        if not pages:
            raise ParseError("empty workbook")
        return pages
