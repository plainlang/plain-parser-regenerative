"""Reads a test plain file: the test scenarios of one functionality."""

from dataclasses import dataclass, field

from plain_parser import linked_resources, liquid_templates, loaders, plain_file, plain_spec
from plain_parser.exceptions import PlainSyntaxError
from plain_parser.fences import FenceTracker

MODULE_KEY = "module"
FUNC_ID_KEY = "func_id"
SECTIONS = [plain_spec.CONFORMANCE_TESTS_SECTION, plain_spec.ACCEPTANCE_TESTS_SECTION]


@dataclass
class Scenario:
    id: str
    text: str
    linked_resources: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"id": self.id, "text": self.text, "linked_resources": [dict(link) for link in self.linked_resources]}


@dataclass
class TestPlainFile:
    __test__ = False  # not a test class

    module: str
    func_id: str
    conformance_tests: list[Scenario] = field(default_factory=list)
    acceptance_tests: list[Scenario] = field(default_factory=list)


def _place(name: str) -> str:
    return f"test plain file '{name}'"


def read_binding(plain_source_text: str, name: str) -> tuple[str, str, list[tuple[int, str]]]:
    """The module name and the func-id of the frontmatter, and the numbered lines after the frontmatter."""
    place = _place(name)
    metadata, lines = plain_file.split_frontmatter(plain_source_text, place)
    missing = [key for key in (MODULE_KEY, FUNC_ID_KEY) if key not in metadata]
    extra = [str(key) for key in metadata if key not in (MODULE_KEY, FUNC_ID_KEY)]
    if missing or extra:
        problems = []
        if missing:
            problems.append(f"missing key(s): {', '.join(missing)}")
        if extra:
            problems.append(f"key(s) that are not allowed: {', '.join(extra)}")
        raise PlainSyntaxError(
            f"Plain syntax error: The frontmatter of {place} must hold exactly the keys "
            f"`{MODULE_KEY}` and `{FUNC_ID_KEY}` ({'; '.join(problems)})."
        )
    for key in (MODULE_KEY, FUNC_ID_KEY):
        if not isinstance(metadata[key], str) or not metadata[key].strip():
            raise PlainSyntaxError(f"Plain syntax error: The frontmatter key `{key}` of {place} must be a name.")
    return metadata[MODULE_KEY].strip(), metadata[FUNC_ID_KEY].strip(), lines


def parse_test_plain_file_source(
    plain_source_text: str, name: str, template_dirs: list[str], code_variables: dict
) -> TestPlainFile:
    """Read the text of a test plain file. `code_variables` gets the name and value of each code variable."""
    place = _place(name)

    def error(line: int | None, message: str) -> PlainSyntaxError:
        return plain_file.syntax_error(place, line, message)

    loaders.check_no_base64_blob(plain_source_text, place)
    module, func_id, lines = read_binding(plain_source_text, name)
    lines, variables = plain_file.render_lines(lines, template_dirs, place)

    sections: dict[str, list[plain_file.RawEntry]] = {}
    section = None
    fences = FenceTracker()
    fence_line = None
    for number, line in lines:
        entries = sections.get(section)
        if entries:
            was_open = fences.is_open
            if fences.feed(line):
                if not was_open:
                    fence_line = number
                entries[-1].lines.append(line)
                continue
        if liquid_templates.is_comment(line):
            continue
        stripped = line.strip()
        marker = plain_file.MARKER_PATTERN.match(line)
        if marker:
            marker_name = marker.group(1)
            if marker_name not in SECTIONS:
                raise error(number, f"Invalid section (`{marker_name}`). Allowed sections: {', '.join(SECTIONS)}.")
            if marker_name in sections:
                raise error(number, f"Duplicate section (`{marker_name}`).")
            if marker_name == SECTIONS[0] and sections:
                raise error(number, f"The `{SECTIONS[0]}` section must come before the `{SECTIONS[1]}` section.")
            if marker_name == SECTIONS[1] and not sections:
                raise error(number, f"The `{SECTIONS[0]}` section is missing before the `{SECTIONS[1]}` section.")
            section = marker_name
            sections[section] = []
            continue
        if not stripped:
            if entries:
                entries[-1].lines.append(line)
            continue
        if section is None:
            raise error(number, f"Content before the first section (`{stripped}`).")
        heading = plain_file.HEADING_PATTERN.match(line)
        if heading and len(heading.group(1)) == 1:
            scenario_id = heading.group(2) or ""
            if not plain_file.FUNC_ID_PATTERN.fullmatch(scenario_id):
                raise error(
                    number,
                    f"Invalid scenario id (`{scenario_id}`). An id is lowercase letters and digits, "
                    "with single hyphens between them.",
                )
            if any(entry.func_id == scenario_id for found in sections.values() for entry in found):
                raise error(number, f"Duplicate scenario id `{scenario_id}`.")
            entries.append(plain_file.RawEntry(number, [], scenario_id))
            continue
        if not entries:
            raise error(number, f"Content before the first `# <scenario-id>` heading of the section (`{stripped}`).")
        entries[-1].lines.append(line)
    if fences.is_open:
        raise error(fence_line, "The code block is not closed.")
    for marker_name in SECTIONS:
        if marker_name not in sections:
            raise error(None, f"The `{marker_name}` section is missing.")

    def scenarios(entries: list[plain_file.RawEntry]) -> list[Scenario]:
        result = []
        for entry in entries:
            text, found = variables.restore(entry.text)
            if not text:
                raise error(entry.line, f"Scenario `{entry.func_id}` has no text.")
            for variable in found:
                code_variables[variable["name"]] = variable["value"]
            links = linked_resources.find_links(text, template_dirs, lambda message: error(entry.line, message))
            resources: list[dict] = []
            for _, link in links:
                if link not in resources:
                    resources.append(link)
            result.append(Scenario(entry.func_id, text, resources))
        return result

    return TestPlainFile(module, func_id, scenarios(sections[SECTIONS[0]]), scenarios(sections[SECTIONS[1]]))
