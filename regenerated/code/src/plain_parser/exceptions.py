"""Errors a question of a section tree raises."""

from typing import Any

from ._messages import error_text


class _TreeError(Exception):
    def __init__(self, error: str, **fields: Any) -> None:
        self.name = error
        self.fields = fields
        super().__init__(error_text(error, fields))


class InvalidFridArgument(_TreeError):
    pass


class PlainSyntaxError(_TreeError):
    pass
