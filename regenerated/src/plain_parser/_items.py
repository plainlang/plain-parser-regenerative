"""The links that the items and functionalities of a module hold, and the concepts its definitions and lists name."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterator, Sequence

from plain_parser._markdown import block_token, span_token
from plain_parser._messages import make_finding
from plain_parser._placeholders import Placeholders
from plain_parser._types import Finding

CONCEPT_TOKEN = re.compile(r":[+\-.0-9A-Za-z_]+:")
_DEFINITION = re.compile(r"- :[^:]+:(?:,\s*:[^:]+:)*")
_DEFINED_NAME = re.compile(r":[^:]+:")
_URL_SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.\-]*:")
_REFERENCE_STYLE = ("full", "collapsed", "shortcut")


@dataclass
class LinkRecord:
    """A linked resource: its link token, the block that holds it, its text and its target."""

    token: Any
    block: Any
    text: str
    target: str
    plain: bool
    reference_style: bool


def find_links(tokens: Sequence[Any], placeholders: Placeholders) -> list[LinkRecord]:
    """The links of blocks, in reading order, leaving out comments, images, autolinks and code spans."""
    found: list[LinkRecord] = []
    for token in tokens:
        _walk(token, None, found, placeholders)
    return found


def _walk(token: Any, block: Any, found: list[LinkRecord], placeholders: Placeholders) -> None:
    if isinstance(token, block_token.Quote):
        return
    if isinstance(token, span_token.Link):
        found.append(_record(token, block, placeholders))
        return
    if isinstance(token, (span_token.InlineCode, span_token.Image)):
        return
    if isinstance(token, block_token.BlockToken):
        block = token
    header = getattr(token, "header", None)
    if header is not None:
        _walk(header, block, found, placeholders)
    for child in getattr(token, "children", None) or []:
        _walk(child, block, found, placeholders)


def _record(token: Any, block: Any, placeholders: Placeholders) -> LinkRecord:
    from plain_parser._markdown import link_text

    text = placeholders.as_values(link_text(token))
    plain = all(
        isinstance(child, (span_token.RawText, span_token.HtmlSpan, span_token.EscapeSequence))
        for child in token.children
    )
    plain = plain and text != "" and "`" not in text and "\n" not in text
    return LinkRecord(token, block, text, placeholders.as_values(token.target), plain, token.dest_type in _REFERENCE_STYLE)


def clean_form(target: str) -> str:
    """The target with no empty segment, no `.` segment and no `..` after a name; `.` when nothing is left."""
    kept: list[str] = []
    for segment in target.split("/"):
        if segment in ("", "."):
            continue
        if segment == "..":
            if kept and kept[-1] != "..":
                kept.pop()
            else:
                kept.append(segment)
        else:
            kept.append(segment)
    return "/".join(kept) or "."


def link_faults(link: LinkRecord) -> Iterator[tuple[str, dict[str, Any]]]:
    """The name and fields of each error of a link."""
    target = link.target
    if not link.plain:
        yield "link-text-empty-or-not-plain", {"target": target}
    if _URL_SCHEME.match(target) or target.startswith("/") or target.startswith("\\"):
        yield "link-not-relative", {"text": link.text, "target": target}
        return
    if target.endswith(".plain"):
        yield "link-to-plain-file", {"target": target}
    clean = clean_form(target)
    if clean != target:
        yield "link-target-path-not-simplified", {"target": target, "clean": clean}
    if link.reference_style and link.plain:
        yield "link-in-unsupported-form", {"text": link.text, "target": target}


def target_faults(target: str) -> list[str]:
    """The names of the errors of a link target alone that keep the link from being located."""
    found = []
    if _URL_SCHEME.match(target) or target.startswith("/") or target.startswith("\\"):
        return ["link-not-relative"]
    if target.endswith(".plain"):
        found.append("link-to-plain-file")
    if clean_form(target) != target:
        found.append("link-target-path-not-simplified")
    return found


def definition_findings(markdown: str, about: dict[str, Any], line: int | None) -> list[Finding]:
    """The faults of the text of a `definitions` item: no definition, or a name that is no concept token."""
    found = _DEFINITION.search(markdown)
    if found is None:
        return [make_finding("definition-not-starting-with-concept", {"markdown": markdown}, about, line)]
    return [
        make_finding("invalid-concept-name", {"candidate": name}, about, line)
        for name in _DEFINED_NAME.findall(found.group())
        if not CONCEPT_TOKEN.fullmatch(name)
    ]


def concept_entry_lines(frontmatter: dict[str, Any], directive: str) -> list[list[str]]:
    """The entry lines of each text or mapping entry of a concept list, none for a list that cannot be checked."""
    value = frontmatter.get(directive)
    if value == "":
        return []
    entries = [value] if isinstance(value, str) else value
    if not isinstance(entries, list):
        return []
    found: list[list[str]] = []
    for entry in entries:
        if isinstance(entry, str):
            found.append(["- " + entry])
        elif isinstance(entry, dict):
            found.append([_mapping_line(key, each) for key, each in entry.items()])
    return found


def concept_of_entry(lines: list[str]) -> str | None:
    """The concept token an entry names, or None when its entry lines are not exactly `- ` and one concept token."""
    if len(lines) == 1 and lines[0].startswith("- ") and CONCEPT_TOKEN.fullmatch(lines[0][2:]):
        return lines[0][2:]
    return None


def concept_list_findings(frontmatter: dict[str, Any], path: str) -> list[Finding]:
    """A finding for each entry of `exported_concepts` and `required_concepts` that is not one concept token."""
    module = path[: -len(".plain")] if path.endswith(".plain") else path
    findings: list[Finding] = []
    for directive in ("exported_concepts", "required_concepts"):
        for lines in concept_entry_lines(frontmatter, directive):
            if concept_of_entry(lines) is not None:
                continue
            findings.append(
                make_finding(
                    "concept-list-item-not-one-concept",
                    {"directive": directive, "entry": lines[0] if lines else ""},
                    {"file": path},
                    None,
                    {"module": module},
                )
            )
    return findings


def _mapping_line(key: str, value: Any) -> str:
    if value == "":
        return f"- {key}:"
    if isinstance(value, str):
        return f"- {key}: {value}"
    return f"- {key}: {value!r}"
