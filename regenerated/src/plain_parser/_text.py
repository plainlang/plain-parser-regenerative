"""A plain file as text: its line ends, base64 blobs, frontmatter and Liquid render."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Sequence

import yaml

from plain_parser._liquid import LiquidRender, render_liquid
from plain_parser._messages import make_finding, position_part
from plain_parser._types import Finding

_LINE_END = re.compile(r"\r\n|\r")
_BASE64_BLOB = re.compile(r"(?:data:[A-Za-z0-9.+_-]+/[A-Za-z0-9.+_-]+;base64,)?[A-Za-z0-9+/_-]{8192,}={0,2}")
_DELIMITER_LINE = re.compile(r"---[ \t]*")


def normalize_line_ends(text: str) -> str:
    """The text with `\\n` for each of its `\\r\\n`, lone `\\r` and `\\n` line ends."""
    return _LINE_END.sub("\n", text)


def base64_blob_lengths(text: str) -> list[int]:
    return [len(found.group()) for found in _BASE64_BLOB.finditer(text)]


def frontmatter_span(lines: Sequence[str]) -> tuple[int, int] | None:
    """The indexes of the two delimiter lines of the frontmatter, or None where the file has none."""
    for first, line in enumerate(lines):
        if not line.strip():
            continue
        if _DELIMITER_LINE.fullmatch(line):
            for last in range(first + 1, len(lines)):
                if _DELIMITER_LINE.fullmatch(lines[last]):
                    return first, last
        return None
    return None


class _FrontmatterLoader(yaml.BaseLoader):
    """YAML with no type resolution, where a key met twice in one mapping fails."""

    def construct_mapping(self, node: yaml.Node, deep: bool = False) -> dict[Any, Any]:
        if isinstance(node, yaml.MappingNode):
            seen: set[Any] = set()
            for key_node, _ in node.value:
                key = self.construct_object(key_node, deep=True)
                try:
                    if key in seen:
                        raise yaml.constructor.ConstructorError(
                            None, None, f"found a duplicate key {key!r}", key_node.start_mark
                        )
                    seen.add(key)
                except TypeError:
                    break  # an unhashable key, which the loader itself refuses
        return super().construct_mapping(node, deep=deep)


@dataclass
class FrontmatterRead:
    """What the YAML of a frontmatter gives: a mapping, or why it is none."""

    mapping: dict[str, Any] | None
    yaml_error: str | None = None
    not_mapping: bool = False


def load_frontmatter(yaml_text: str) -> FrontmatterRead:
    try:
        value = yaml.load(yaml_text, Loader=_FrontmatterLoader)  # noqa: S506 - the loader resolves no types
    except yaml.YAMLError as error:
        return FrontmatterRead(None, yaml_error=str(error))
    if value is None:
        return FrontmatterRead({})
    if isinstance(value, dict):
        return FrontmatterRead(value)
    return FrontmatterRead(None, not_mapping=True)


@dataclass
class TextRead:
    """What reading a file's text gives, before anything is known of its structure."""

    lines: list[str]
    frontmatter: FrontmatterRead | None
    base64_lengths: list[int]
    liquid: LiquidRender


def read_text(text: str, template_dirs: Sequence[str], template_name: str) -> TextRead:
    normalized = normalize_line_ends(text)
    lines = normalized.split("\n")
    span = frontmatter_span(lines)
    frontmatter = None
    if span is not None:
        first, last = span
        frontmatter = load_frontmatter("\n".join(lines[first + 1 : last]))
        lines = lines[:first] + [""] * (last - first + 1) + lines[last + 1 :]
    return TextRead(
        lines=lines,
        frontmatter=frontmatter,
        base64_lengths=base64_blob_lengths(normalized),
        liquid=render_liquid("\n".join(lines), template_dirs, template_name),
    )


def base64_findings(read: TextRead, path: str) -> list[Finding]:
    return [make_finding("base64-data-in-plain-file", {"length": length}, {"file": path}) for length in read.base64_lengths]


def liquid_findings(read: TextRead, path: str) -> list[Finding]:
    fault = read.liquid.fault
    if fault is None:
        return []
    parts = {"where": position_part(fault.fields)} if fault.name in ("invalid-liquid", "liquid-render-error") else None
    return [make_finding(fault.name, fault.fields, {"file": path}, fault.line, parts)]
