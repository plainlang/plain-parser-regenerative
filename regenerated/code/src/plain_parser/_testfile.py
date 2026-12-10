"""Reading one test plain file: its frontmatter, Liquid, sections, scenarios and their text."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

from plain_parser._items import LinkRecord, find_links
from plain_parser._markdown import BlankLine, block_token, markdown_session, parse
from plain_parser._messages import make_finding
from plain_parser._placeholders import Placeholders
from plain_parser._text import liquid_findings, normalize_line_ends, read_text
from plain_parser._types import Finding, TestFileResult

CONFORMANCE = "conformance tests"
ACCEPTANCE = "acceptance tests"
SECTION_LINES = {"***conformance tests***": CONFORMANCE, "***acceptance tests***": ACCEPTANCE}
_SCENARIO_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_FENCE_OPEN = re.compile(r"(`{3,}|~{3,})")


@dataclass
class ScenarioBuilder:
    """A scenario being read: its heading, and the text lines under it with the line of the file each comes from."""

    heading: str
    line: int
    valid: bool
    lines: list[str] = field(default_factory=list)
    numbers: list[int] = field(default_factory=list)


@dataclass
class LinkInfo:
    """A link of a scenario: what the link checks need of it, and the file line of the block that holds it."""

    record: LinkRecord
    line: int


@dataclass
class ScenarioDetail:
    """What the project checks need of a scenario: its place, its links and the text its concepts are read from."""

    id: str
    section: str
    line: int
    links: list[LinkInfo]
    text: str


@dataclass
class TestFileDetail:
    """What reading a test plain file gives, and the scenarios in more detail than the result holds them."""

    __test__ = False

    result: TestFileResult
    scenarios: list[ScenarioDetail]


@dataclass
class Scope:
    """Where a line of the file sits: the section open and the scenario it is in."""

    section: str | None = None
    scenario_id: str | None = None

    def about(self, path: str) -> dict[str, Any]:
        about: dict[str, Any] = {"file": path}
        if self.section is not None:
            about["section"] = self.section
        if self.scenario_id is not None:
            about["scenario_id"] = self.scenario_id
        return about


class TestFileReader:
    __test__ = False

    def __init__(self, path: str, text: str, origins: Sequence[int], placeholders: Placeholders, renderer: Any) -> None:
        self.path = path
        self.lines = text.split("\n")
        self.origins = origins
        self.placeholders = placeholders
        self.renderer = renderer
        self.findings: list[Finding] = []

        self.section: str | None = None
        self.seen: list[str] = []
        self.scenario: ScenarioBuilder | None = None
        self.scenario_ids: set[str] = set()
        self.scenarios: dict[str, list[dict[str, Any]]] = {CONFORMANCE: [], ACCEPTANCE: []}
        self.details: list[ScenarioDetail] = []
        self.fence: tuple[str, int] | None = None
        self.preamble_reported = False
        self.preamble_quiet = False
        self.heading_seen: dict[str, bool] = {}
        self.unknown_section = False
        self.out_of_order = False

    # -- findings

    def origin(self, number: int) -> int:
        return self.origins[min(max(number, 1), len(self.origins)) - 1]

    def fail(self, name: str, fields: dict[str, Any], scope: Scope, number: int | None) -> None:
        line = None if number is None else self.origin(number)
        self.findings.append(make_finding(name, fields, scope.about(self.path), line))

    def scope(self) -> Scope:
        """The section open and the valid id of the scenario the current line is in."""
        scenario = self.scenario
        return Scope(self.section, scenario.heading if scenario is not None and scenario.valid else None)

    def values(self, text: str) -> str:
        return self.placeholders.as_values(text)

    # -- reading

    def read(self) -> None:
        previous_comment: str | None = None
        for index, line in enumerate(self.lines):
            number = index + 1
            if self.fence is not None:
                self._in_fence(line, number)
                previous_comment = None
                continue
            kind = self._kind(line)
            joined = (
                previous_comment is not None
                and kind in ("section", "text")
                and not (kind == "text" and self._opens_fence(line))
                and not self._starts_block(previous_comment, line)
            )
            if joined:
                self.fail("test-file-line-joined-to-comment", {}, Scope(self.section) if kind == "section" else self.scope(), number)
            previous_comment = line if kind == "comment" else None
            if kind == "blank":
                self._add(line, number)
            elif kind == "section":
                self._section(line, number, joined)
            elif kind == "heading":
                self._heading(line, number)
            elif kind == "text":
                if joined:
                    self._add(line, number)
                else:
                    self._text(line, number)
                    self._open_fence(line)
        self._finish()

    def _kind(self, line: str) -> str:
        if not line.strip(" \t"):
            return "blank"
        if line.lstrip(" \t").startswith(">"):
            return "comment"
        if line.startswith("***"):
            return "section"
        stripped = line.rstrip(" \t")
        if stripped == "#" or stripped.startswith("# "):
            return "heading"
        return "text"

    def _opens_fence(self, line: str) -> bool:
        return _FENCE_OPEN.match(line.lstrip(" \t")) is not None

    def _open_fence(self, line: str) -> None:
        found = _FENCE_OPEN.match(line.lstrip(" \t"))
        if found is not None:
            self.fence = (found.group()[0], len(found.group()))

    def _in_fence(self, line: str, number: int) -> None:
        self._add(line, number)
        char, size = self.fence  # type: ignore[misc]
        stripped = line.strip(" \t")
        if stripped and set(stripped) == {char} and len(stripped) >= size:
            self.fence = None

    def _starts_block(self, comment: str, line: str) -> bool:
        """Whether CommonMark reads the line under a comment line as a block of its own that may interrupt it."""
        blocks = [block for block in parse(comment + "\n" + line + "\n").children if not isinstance(block, BlankLine)]
        if len(blocks) < 2:
            return False
        return isinstance(blocks[1], (block_token.ThematicBreak, block_token.List, block_token.HtmlBlock))

    def _add(self, line: str, number: int) -> None:
        if self.scenario is not None:
            self.scenario.lines.append(line)
            self.scenario.numbers.append(number)

    # -- sections

    def _section(self, line: str, number: int, joined: bool) -> None:
        raw = line.rstrip(" \t")
        name = SECTION_LINES.get(raw)
        self._close_scenario()
        self.preamble_quiet = False
        if name is None:
            if not joined:
                self.unknown_section = True
                self.fail("unknown-test-file-section", {"raw": self.values(raw)}, Scope(self.section), number)
            return
        if not joined:
            if name in self.seen:
                self.fail("duplicate-test-file-section", {"heading": name}, Scope(self.section), number)
            elif name == ACCEPTANCE and CONFORMANCE not in self.seen:
                self.out_of_order = True
                self.fail("test-file-sections-out-of-order", {}, Scope(self.section), number)
        if name not in self.seen:
            self.seen.append(name)
        self.section = name

    def _heading(self, line: str, number: int) -> None:
        text = self.values(line.rstrip(" \t")[1:].strip(" \t"))
        self._close_scenario()
        if self.section is None:
            self.preamble_quiet = True
            self.fail("scenario-before-first-section", {"scenario_id": text}, Scope(), number)
            return
        valid = _SCENARIO_ID.fullmatch(text) is not None
        if not valid:
            self.fail("invalid-scenario-id", {"raw": text}, Scope(self.section), number)
        elif text in self.scenario_ids:
            self.fail("duplicate-scenario-id", {"scenario_id": text}, Scope(self.section, text), number)
        if valid:
            self.scenario_ids.add(text)
        self.scenario = ScenarioBuilder(text, number, valid)
        self.heading_seen[self.section] = True

    def _text(self, line: str, number: int) -> None:
        if self.section is None:
            if not self.preamble_reported and not self.preamble_quiet:
                self.preamble_reported = True
                self.fail("content-before-first-test-file-section", {"raw": self.values(line)}, Scope(), number)
            return
        if self.scenario is None:
            if not self.heading_seen.get(self.section, False):
                self.heading_seen[self.section] = True
                self.fail(
                    "content-before-first-scenario",
                    {"heading": self.section, "raw": self.values(line)},
                    Scope(self.section),
                    number,
                )
            return
        self._add(line, number)

    # -- scenarios

    def _close_scenario(self) -> None:
        scenario, self.scenario = self.scenario, None
        if scenario is None or self.section is None:
            return
        scope = Scope(self.section, scenario.heading if scenario.valid else None)
        text, variables, links = self._text_of(scenario)
        if not text:
            self.fail("scenario-without-text", {"scenario_id": scenario.heading}, scope, scenario.line)
        entry: dict[str, Any] = {
            "id": scenario.heading,
            "text": text,
            "linked_resources": [{"text": info.record.text, "target": info.record.target} for info in links],
        }
        if variables:
            entry["code_variables"] = variables
        self.scenarios[self.section].append(entry)
        self.details.append(
            ScenarioDetail(scenario.heading, self.section, self.origin(scenario.line), links, self.placeholders.as_values(text))
        )

    def _text_of(self, scenario: ScenarioBuilder) -> tuple[str, list[dict[str, Any]], list[LinkInfo]]:
        document = parse("\n".join(scenario.lines) + "\n")
        blocks = list(document.children)
        records = find_links(blocks, self.placeholders)
        raw = "".join(self.renderer.render(block) for block in blocks).strip("\n")
        links = [
            LinkInfo(record, self.origin(scenario.numbers[min(record.block.line_number, len(scenario.numbers)) - 1]))
            for record in records
        ]
        return self.placeholders.as_names(raw), self.placeholders.held_by(raw), links

    def _finish(self) -> None:
        if self.fence is not None and self.scenario is not None:
            scenario = self.scenario
            scope = Scope(self.section, scenario.heading if scenario.valid else None)
            self.fail("scenario-code-block-not-closed", {"scenario_id": scenario.heading}, scope, scenario.line)
            self.scenario = None
            self.unknown_section = True  # no section is reported missing after an open fence
        elif self.fence is not None:
            self.unknown_section = True
        self._close_scenario()
        if not self.unknown_section and not self.out_of_order:
            for name in (CONFORMANCE, ACCEPTANCE):
                if name not in self.seen:
                    self.fail("missing-test-file-section", {"heading": name}, Scope(), None)


def read_test_file_detail(
    path: str,
    text: str,
    template_dirs: list[str],
    wants_body: Callable[[str, str | None], bool] | None = None,
) -> TestFileDetail:
    """Read a test plain file; `wants_body` is asked, once the frontmatter names a module, whether to read the body."""
    about = {"file": path}
    read = read_text(text, template_dirs, path)
    findings: list[Finding] = []
    module: str | None = None
    func_id: str | None = None

    frontmatter = read.frontmatter
    if frontmatter is None or frontmatter.not_mapping:
        findings.append(make_finding("test-file-without-module-and-func-id", {}, about))
    elif frontmatter.yaml_error is not None:
        findings.append(make_finding("test-file-frontmatter-not-yaml", {"yaml_error": frontmatter.yaml_error}, about))
    else:
        mapping = frontmatter.mapping or {}
        if "module" not in mapping or "func_id" not in mapping:
            findings.append(make_finding("test-file-without-module-and-func-id", {}, about))
        values: dict[str, str | None] = {}
        for key in ("module", "func_id"):
            if key not in mapping:
                continue
            value = mapping[key]
            if isinstance(value, str) and value.strip(" \t"):
                values[key] = value.strip(" \t")
            else:
                findings.append(make_finding("test-file-empty-frontmatter-key", {"key": key}, about))
        module, func_id = values.get("module"), values.get("func_id")
        for key in mapping:
            if key not in ("module", "func_id"):
                findings.append(make_finding("test-file-unknown-frontmatter-key", {"key": key}, about))

    if wants_body is not None and module is not None and not wants_body(module, func_id):
        return TestFileDetail(TestFileResult(module, func_id, None, None, findings), [])

    rendered = read.liquid
    findings.extend(liquid_findings(read, path))
    conformance: list[dict[str, Any]] | None = None
    acceptance: list[dict[str, Any]] | None = None
    details: list[ScenarioDetail] = []
    if rendered.text is not None:
        placeholders = Placeholders(rendered.code_variables)
        with markdown_session(placeholders) as renderer:
            reader = TestFileReader(path, normalize_line_ends(rendered.text), rendered.origins, placeholders, renderer)
            reader.read()
        findings.extend(reader.findings)
        if not reader.findings:
            conformance, acceptance = reader.scenarios[CONFORMANCE], reader.scenarios[ACCEPTANCE]
            details = reader.details
    return TestFileDetail(TestFileResult(module, func_id, conformance, acceptance, findings), details)


def read_test_file(path: str, text: str, template_dirs: list[str]) -> TestFileResult:
    return read_test_file_detail(path, text, template_dirs).result
