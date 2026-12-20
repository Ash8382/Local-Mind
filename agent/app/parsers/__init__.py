from app.parsers.base import ParseError, get_parser, supported_extensions

# Import modules so @register side effects populate the registry.
from app.parsers import docx, pdf, text, xlsx  # noqa: F401, E402

__all__ = ["ParseError", "get_parser", "supported_extensions"]
