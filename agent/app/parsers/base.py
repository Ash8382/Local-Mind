from pathlib import Path

from app.core.models import ParsedPage


class ParseError(Exception):
    pass


class Parser:
    extensions: set[str] = set()

    def parse(self, path: Path) -> list[ParsedPage]:
        raise NotImplementedError


_registry: dict[str, Parser] = {}


def register(parser_cls: type[Parser]) -> type[Parser]:
    instance = parser_cls()
    for ext in instance.extensions:
        _registry[ext.lower()] = instance
    return parser_cls


def get_parser(extension: str) -> Parser | None:
    return _registry.get(extension.lower())


def supported_extensions() -> set[str]:
    return set(_registry)
