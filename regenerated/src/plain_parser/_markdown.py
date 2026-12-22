"""Markdown as mistletoe reads and writes it."""

from __future__ import annotations

import io
from contextlib import contextmanager
from typing import Any, Iterable, Iterator

import mistletoe
from mistletoe import block_token, span_token
from mistletoe.markdown_renderer import BlankLine, Fragment, LinkReferenceDefinitionBlock, MarkdownRenderer

from plain_parser._placeholders import Placeholders

__all__ = [
    "BlankLine",
    "LinkReferenceDefinitionBlock",
    "block_token",
    "span_token",
    "PlainRenderer",
    "link_text",
    "markdown_session",
    "parse",
    "text_nodes",
    "text_of",
]

TEXT_NODES = (span_token.RawText, span_token.HtmlSpan)


def link_text(token: Any) -> str:
    """The text of a link as CommonMark reads it: its characters, an escape or entity decoded, an inline tag as written."""
    return "".join(_inline_text(child) for child in token.children)


def _inline_text(node: Any) -> str:
    if isinstance(node, TEXT_NODES):
        return node.content
    if isinstance(node, span_token.LineBreak):
        return "\n"
    return "".join(_inline_text(child) for child in getattr(node, "children", None) or [])


class PlainRenderer(MarkdownRenderer):
    """Writes markdown back with each link replaced by the code span `[resource]<text>`."""

    def __init__(self, placeholders: Placeholders) -> None:
        super().__init__()
        self.placeholders = placeholders

    def render_link(self, token: Any) -> Iterable[Fragment]:
        text = self.placeholders.as_values(link_text(token))
        return [Fragment("`[resource]" + text + "`")]


@contextmanager
def markdown_session(placeholders: Placeholders) -> Iterator[PlainRenderer]:
    """A markdown renderer active, so that what is parsed keeps its blank lines, link definitions and HTML."""
    with PlainRenderer(placeholders) as renderer:
        yield renderer


def parse(text: str) -> Any:
    """The Document of a text; the call is made inside a `markdown_session`."""
    return mistletoe.Document(io.StringIO(text))


def text_nodes(token: Any) -> Iterator[str]:
    """The text of each text node of a token and of its descendants, in reading order."""
    pending = [token]
    while pending:
        current = pending.pop()
        if isinstance(current, TEXT_NODES):
            yield current.content
        header = getattr(current, "header", None)
        children = list(getattr(current, "children", None) or [])
        if header is not None:
            children.insert(0, header)
        pending.extend(reversed(children))


def text_of(token: Any) -> str:
    """The text of the text nodes of a token, joined as they stand."""
    return "".join(text_nodes(token))
