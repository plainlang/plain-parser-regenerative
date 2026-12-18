"""The structure of a rendered module: its sections, list items, functionalities and comments, with the faults of each."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Sequence

from plain_parser._items import LinkRecord, definition_findings, find_links, link_faults
from plain_parser._markdown import (
    BlankLine,
    LinkReferenceDefinitionBlock,
    block_token,
    markdown_session,
    parse,
    span_token,
    text_of,
)
from plain_parser._messages import make_finding
from plain_parser._placeholders import Placeholders
from plain_parser._types import Finding

DEFINITIONS = "definitions"
FUNCTIONAL_SPECS = "functional specs"
SECTION_NAMES = (DEFINITIONS, "implementation reqs", "test reqs", FUNCTIONAL_SPECS)
TEST_SECTION_LINES = ("***conformance tests***", "***acceptance tests***")
_FUNC_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


@dataclass
class Where:
    """Where a fault sits, as the `about` of its finding says it."""

    section: str | None = None
    item: int | None = None
    func_id: str | None = None

    def about(self, path: str) -> dict[str, Any]:
        about: dict[str, Any] = {"file": path}
        if self.section is not None:
            about["section"] = self.section
        if self.item is not None:
            about["item"] = self.item
        if self.func_id is not None:
            about["func_id"] = self.func_id
        return about


@dataclass
class SpecItemRecord:
    """A top-level list item of a list section."""

    number: int
    token: Any
    line: int


@dataclass
class FunctionalityRecord:
    """A functionality: its func-id, the line of its heading and the blocks of its body."""

    func_id: str
    line: int
    blocks: list[Any] = field(default_factory=list)
    has_body: bool = False


def test_section_findings(
    path: str, text: str, origins: Sequence[int], placeholders: Placeholders
) -> list[Finding]:
    """A finding for each line of the text that reads `***conformance tests***` or `***acceptance tests***`."""
    found = []
    for number, line in enumerate(text.split("\n"), start=1):
        for part in placeholders.as_values(line).split("\n"):
            stripped = part.strip(" \t")
            if stripped in TEST_SECTION_LINES:
                heading = stripped[3:-3]
                found.append(
                    make_finding("test-section-in-module", {"heading": heading}, {"file": path}, _origin(origins, number))
                )
                break
    return found


def _origin(origins: Sequence[int], number: int) -> int:
    return origins[min(max(number, 1), len(origins)) - 1]


def marker_name(paragraph: Any, placeholders: Placeholders) -> str | None:
    """The name a paragraph that is a section marker holds between its asterisks, else None."""
    emphasis = paragraph.children
    if len(emphasis) != 1 or not isinstance(emphasis[0], span_token.Emphasis) or emphasis[0].delimiter != "*":
        return None
    strong = emphasis[0].children
    if len(strong) != 1 or not isinstance(strong[0], span_token.Strong) or strong[0].delimiter != "*":
        return None
    parts = []
    for node in strong[0].children:
        if isinstance(node, (span_token.RawText, span_token.HtmlSpan)):
            parts.append(node.content)
        elif (
            isinstance(node, span_token.EscapeSequence)
            and len(node.children) == 1
            and isinstance(node.children[0], span_token.RawText)
        ):
            parts.append(node.children[0].content)
        else:
            return None
    return placeholders.as_values("".join(parts))


class StructureReader:
    def __init__(self, path: str, text: str, origins: Sequence[int], placeholders: Placeholders) -> None:
        self.path = path
        self.lines = text.split("\n")
        self.total = len(self.lines) - (1 if self.lines[-1] == "" else 0)
        self.origins = origins
        self.placeholders = placeholders
        self.findings: list[Finding] = []
        self.next_line: dict[int, int] = {}

        self.section: str | None = None
        self.unknown = False
        self.markers = 0
        self.opened: list[str] = []
        self.item_counts: dict[str, int] = {}
        self.items: dict[str, list[SpecItemRecord]] = {name: [] for name in SECTION_NAMES}
        self.functionalities: list[FunctionalityRecord] = []
        self.link_lines: dict[str, list[list[int]]] = {name: [] for name in SECTION_NAMES}
        self.func_ids: set[str] = set()
        self.func: FunctionalityRecord | None = None
        self.headings_seen = False

    # -- findings

    def fail(
        self, name: str, fields: dict[str, Any], where: Where, line: int | None, parts: dict[str, str] | None = None
    ) -> None:
        origin = None if line is None else _origin(self.origins, line)
        self.findings.append(make_finding(name, fields, where.about(self.path), origin, parts))

    def raw(self, token: Any) -> str:
        """The text a finding quotes for a block."""
        if isinstance(token, (block_token.CodeFence, block_token.BlockCode)):
            content = token.children[0].content if token.children else ""
            text = content[:-1] if content.endswith("\n") else content
        elif isinstance(token, block_token.HtmlBlock):
            text = token.children[0].content if token.children else ""
        elif isinstance(token, block_token.ThematicBreak):
            text = ""
        elif isinstance(token, block_token.List):
            text = text_of(token.children[0]) if token.children else ""
        else:
            text = text_of(token)
        return self.placeholders.as_values(text)

    # -- where a block sits

    def where(self) -> Where:
        """Where a top-level block of the open section sits."""
        if self.unknown or self.section is None:
            return Where()
        if self.section == FUNCTIONAL_SPECS:
            return Where(self.section, None, self.func.func_id if self.func else None)
        return Where(self.section)

    # -- reading

    def read(self, document: Any) -> None:
        self._index(document.children, self.total + 1)
        for block in document.children:
            self._top(block)
        self._close_section()

    def _index(self, children: Sequence[Any], after: int) -> None:
        """Note, for each block, the line of the block that follows it in reading order."""
        for position, child in enumerate(children):
            following = children[position + 1].line_number if position + 1 < len(children) else after
            self.next_line[id(child)] = following
            if isinstance(child, (block_token.List, block_token.ListItem)):
                self._index(child.children, following)

    def _top(self, block: Any) -> None:
        if isinstance(block, BlankLine):
            self._body(block, counts=False)
        elif isinstance(block, LinkReferenceDefinitionBlock):
            self._body(block, counts=True)
        elif isinstance(block, block_token.Quote):
            self._comment(block, self.where())
        elif isinstance(block, block_token.Paragraph):
            name = marker_name(block, self.placeholders)
            if name is None:
                self._misplaced(block)
            else:
                self._marker(name, block)
        elif isinstance(block, block_token.List):
            self._list(block)
        elif isinstance(block, block_token.Heading):
            self._heading(block)
        elif isinstance(block, block_token.SetextHeading):
            self._setext(block)
        else:
            self._misplaced(block)
            if isinstance(block, block_token.HtmlBlock):
                self._html_lines(block)

    def _body(self, block: Any, *, counts: bool) -> None:
        """A block that is part of the body of the open functionality, when there is one."""
        if self.func is not None:
            self.func.blocks.append(block)
            if counts:
                self.func.has_body = True

    def _misplaced(self, block: Any) -> None:
        """A paragraph or other block that sits at the top level of the open section."""
        if self.unknown:
            return
        if self.section == FUNCTIONAL_SPECS:
            if self.headings_seen:
                self._body(block, counts=True)
            else:
                self.fail("content-before-first-functionality", {"raw": self.raw(block)}, self.where(), block.line_number)
            return
        name = "text-outside-functional-specs" if isinstance(block, block_token.Paragraph) else "block-outside-functional-specs"
        self.fail(name, {"raw": self.raw(block)}, self.where(), block.line_number)

    def _setext(self, block: Any) -> None:
        if self.unknown:
            return
        if self.section == FUNCTIONAL_SPECS and self.headings_seen:
            self.fail("underlined-heading", {"raw": self.raw(block)}, self.where(), block.line_number)
        else:
            self._misplaced(block)

    # -- sections

    def _marker(self, name: str, block: Any) -> None:
        before = Where(None if self.unknown else self.section)
        self._close_section()
        first = self.markers == 0
        self.markers += 1
        if name not in SECTION_NAMES:
            self.fail("unknown-section", {"heading": name}, before, block.line_number)
            self.section, self.unknown = None, True
            return
        if name in self.opened:
            self.fail("duplicate-section", {"heading": name}, before, block.line_number)
        else:
            if name == DEFINITIONS and not first:
                self.fail("definitions-section-not-first", {}, before, block.line_number)
            self.opened.append(name)
        self.section, self.unknown = name, False
        self.headings_seen = False
        self.func = None

    def _close_section(self) -> None:
        """The open section ends, at a marker or at the end of the module."""
        if self.unknown or self.section != FUNCTIONAL_SPECS:
            return
        self._close_functionality(suppress_empty=False)
        if not self.headings_seen:
            self.fail("functional-specs-without-functionality", {}, Where(FUNCTIONAL_SPECS), None)

    # -- functionalities

    def _close_functionality(self, *, suppress_empty: bool) -> None:
        func = self.func
        if func is None:
            return
        if not func.has_body and not suppress_empty:
            self.fail("functionality-without-body", {"func_id": func.func_id}, Where(FUNCTIONAL_SPECS, None, func.func_id), func.line)
        self.functionalities.append(func)
        self.func = None

    def _heading(self, block: Any) -> None:
        text = self.placeholders.as_values(text_of(block))
        if self.unknown:
            return
        if self.section != FUNCTIONAL_SPECS:
            self.fail("heading-outside-functional-specs", {"raw": text}, self.where(), block.line_number)
            return
        self._close_functionality(suppress_empty=block.level != 1)
        self.headings_seen = True
        where = Where(FUNCTIONAL_SPECS)
        if block.level != 1:
            self.fail("heading-not-level-one", {"level": block.level, "raw": text}, where, block.line_number)
        elif not _FUNC_ID.fullmatch(text):
            self.fail("invalid-func-id", {"raw": text}, where, block.line_number)
        else:
            if text in self.func_ids:
                self.fail("duplicate-func-id", {"func_id": text}, Where(FUNCTIONAL_SPECS, None, text), block.line_number)
            self.func_ids.add(text)
            self.func = FunctionalityRecord(text, block.line_number)

    # -- lists and comments

    def _list(self, block: Any) -> None:
        if self.unknown:
            self._check_items(block, lambda: Where())
        elif self.section is None:
            self.fail("list-before-first-section", {"raw": self.raw(block)}, Where(), block.line_number)
            self._check_items(block, lambda: Where())
        elif self.section == FUNCTIONAL_SPECS:
            if self.headings_seen:
                self._body(block, counts=True)
            else:
                self.fail("content-before-first-functionality", {"raw": self.raw(block)}, self.where(), block.line_number)
            self._check_items(block, self.where)
        else:
            section = self.section
            for item in block.children:
                number = self.item_counts.get(section, 0) + 1
                self.item_counts[section] = number
                self.items[section].append(SpecItemRecord(number, item, item.line_number))
                self._check_item(item, Where(section, number))

    def _check_items(self, block: Any, where: Any) -> None:
        for item in block.children:
            self._check_item(item, where())

    def _check_item(self, item: Any, where: Where) -> None:
        """The faults of a list item and of the items and blocks nested in it."""
        children = [child for child in item.children if not isinstance(child, BlankLine)]
        if not children or isinstance(children[0], block_token.Quote):
            self.fail("list-item-empty-or-starts-with-comment", {}, where, item.line_number)
        for child in item.children:
            if isinstance(child, block_token.List):
                for nested in child.children:
                    self._check_item(nested, where)
            elif isinstance(child, block_token.SetextHeading):
                self.fail("underlined-heading", {"raw": self.raw(child)}, where, child.line_number)
            elif isinstance(child, block_token.Quote):
                self._comment(child, where)

    def _comment(self, quote: Any, where: Where) -> None:
        """A comment: a line joined to it without a `>` fails, once."""
        last: Any = quote
        while isinstance(last, (block_token.Quote, block_token.List, block_token.ListItem)) and last.children:
            last = last.children[-1]
        if not isinstance(last, block_token.Paragraph):
            return
        for number in range(quote.line_number + 1, self.next_line.get(id(quote), self.total + 1)):
            line = self.lines[number - 1].lstrip()
            if not line:
                return
            if not line.startswith(">"):
                self.fail("line-joined-to-comment", {}, where, number)
                return

    def _html_lines(self, block: Any) -> None:
        """A line of an HTML block that read alone is a level-1 heading or a section marker fails, once."""
        content = block.children[0].content if block.children else ""
        for offset, line in enumerate(content.split("\n")):
            alone = parse(line + "\n").children
            first = alone[0] if alone else None
            heading_like = (isinstance(first, block_token.Heading) and first.level == 1) or (
                isinstance(first, block_token.Paragraph) and marker_name(first, self.placeholders) is not None
            )
            if heading_like:
                self.fail("line-inside-html-block", {}, self.where(), block.line_number + offset)
                return


def _strip_comments(token: Any) -> None:
    """Leave the comments out of a list, its items and the lists nested in them."""
    if isinstance(token, (block_token.List, block_token.ListItem)):
        token.children = [child for child in token.children if not isinstance(child, block_token.Quote)]
        for child in token.children:
            _strip_comments(child)


@dataclass
class Rendered:
    """The text of an item or a body: as markdown, as findings quote it, and what it holds."""

    markdown: str
    plain: str
    variables: list[dict[str, Any]]
    links: list[LinkRecord]


def _render(renderer: Any, tokens: Sequence[Any], placeholders: Placeholders) -> Rendered:
    kept = [token for token in tokens if not isinstance(token, block_token.Quote)]
    for token in kept:
        _strip_comments(token)
    links = find_links(kept, placeholders)
    text = "".join(renderer.render(token) for token in kept).strip("\n")
    return Rendered(placeholders.as_names(text), placeholders.as_values(text), placeholders.held_by(text), links)


def _resources(rendered: Rendered) -> list[dict[str, str]]:
    return [{"text": link.text, "target": link.target} for link in rendered.links]


def build_tree(reader: StructureReader, renderer: Any) -> dict[str, Any]:
    """The tree of a module without a structure fault, with the faults of its links and definitions found on the way."""
    tree: dict[str, Any] = {}
    for name in SECTION_NAMES:
        if name not in reader.opened:
            continue
        if name == FUNCTIONAL_SPECS:
            tree[name] = [_functionality_entry(reader, renderer, record) for record in reader.functionalities]
        else:
            tree[name] = [_item_entry(reader, renderer, name, record) for record in reader.items[name]]
    return tree


def _check_links(reader: StructureReader, rendered: Rendered, where: Where) -> None:
    for link in rendered.links:
        for name, fields in link_faults(link):
            reader.fail(name, fields, where, link.block.line_number, {"where": ""})


def _item_entry(reader: StructureReader, renderer: Any, section: str, record: SpecItemRecord) -> dict[str, Any]:
    rendered = _render(renderer, [record.token], reader.placeholders)
    reader.link_lines[section].append([_origin(reader.origins, link.block.line_number) for link in rendered.links])
    where = Where(section, record.number)
    _check_links(reader, rendered, where)
    if section == DEFINITIONS:
        for found in definition_findings(
            rendered.plain, where.about(reader.path), _origin(reader.origins, record.line)
        ):
            reader.findings.append(found)
    entry: dict[str, Any] = {"markdown": rendered.markdown}
    if rendered.links:
        entry["linked_resources"] = _resources(rendered)
    if rendered.variables:
        entry["code_variables"] = rendered.variables
    return entry


def _functionality_entry(reader: StructureReader, renderer: Any, record: FunctionalityRecord) -> dict[str, Any]:
    rendered = _render(renderer, record.blocks, reader.placeholders)
    reader.link_lines[FUNCTIONAL_SPECS].append([_origin(reader.origins, link.block.line_number) for link in rendered.links])
    _check_links(reader, rendered, Where(FUNCTIONAL_SPECS, None, record.func_id))
    entry: dict[str, Any] = {"id": record.func_id, "markdown": rendered.markdown, "linked_resources": _resources(rendered)}
    if rendered.variables:
        entry["code_variables"] = rendered.variables
    entry["conformance_tests"] = []
    entry["acceptance_tests"] = []
    return entry


@dataclass
class Lines:
    """The file line each item of each section of a tree starts on, and the line of each link of each item."""

    items: dict[str, list[int]] = field(default_factory=dict)
    links: dict[str, list[list[int]]] = field(default_factory=dict)


def read_structure(
    path: str, text: str, origins: Sequence[int], placeholders: Placeholders
) -> tuple[list[Finding], dict[str, Any] | None, Lines]:
    """Read the sections, items and functionalities of the rendered text of a module: its findings, its tree, and the
    lines of its items and links.

    The tree is None when a fault of the structure was found."""
    with markdown_session(placeholders) as renderer:
        reader = StructureReader(path, text, origins, placeholders)
        reader.read(parse(text))
        if reader.findings:
            return reader.findings, None, Lines()
        tree = build_tree(reader, renderer)
        lines = Lines()
        for section in SECTION_NAMES:
            if section not in tree:
                continue
            records = reader.functionalities if section == FUNCTIONAL_SPECS else reader.items[section]
            lines.items[section] = [_origin(origins, record.line) for record in records]
            lines.links[section] = reader.link_lines[section]
        return reader.findings, tree, lines
