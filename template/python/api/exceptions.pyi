from typing import Any

class InvalidFridArgument(Exception):
    name: str
    fields: dict[str, Any]

class PlainSyntaxError(Exception):
    name: str
    fields: dict[str, Any]
