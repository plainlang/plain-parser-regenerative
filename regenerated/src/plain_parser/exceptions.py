"""The errors a question of a tree gives its caller, as exceptions."""

from __future__ import annotations

from typing import Any

from plain_parser._messages import id_list_part, make_finding


def _message(name: str, fields: dict[str, Any]) -> str:
    """The message of an error of the topic file of helper functions, every placeholder filled."""
    parts = {"id_list": id_list_part(fields["func_ids"])} if "func_ids" in fields else None
    return make_finding(name, fields, {}, None, parts).message


class InvalidFridArgument(Exception):
    """A func-id or a range given to a question that the tree does not hold."""

    name: str
    fields: dict[str, Any]

    def __init__(self, name: str, fields: dict[str, Any]) -> None:
        super().__init__(_message(name, fields))
        self.name = name
        self.fields = dict(fields)


class PlainSyntaxError(Exception):
    """A tree whose entries disagree about a code variable or a linked file."""

    name: str
    fields: dict[str, Any]

    def __init__(self, name: str, fields: dict[str, Any]) -> None:
        super().__init__(_message(name, fields))
        self.name = name
        self.fields = dict(fields)
