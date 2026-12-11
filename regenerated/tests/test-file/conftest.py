"""Support for the conformance tests of the test-file module: the files of a scenario, the call, the blocks."""

import json
import os
from pathlib import Path

import pytest

from plain_parser import read_test_file

ENTRY = "tests/main/entry-point.plain"

WELL_FORMED = (
    "---\n"
    "module: main\n"
    "func_id: entry-point\n"
    "---\n"
    "\n"
    "***conformance tests***\n"
    "\n"
    "# runs\n"
    "It runs.\n"
    "\n"
    "***acceptance tests***\n"
)
FRONTMATTER = "".join(WELL_FORMED.splitlines(keepends=True)[:4])

# The fields a topic file marks `from`: a library or the machine writes them, no scenario shows them.
FROM_FIELDS = {"yaml_error", "engine_message", "decode_error", "line", "column"}

UNSET = object()


def finding(name, fields=None, line=UNSET, **about):
    """A finding a scenario shows: its name, fields and about, and its line where the scenario shows one."""
    shown = {"name": name, "fields": fields or {}, "about": {"file": ENTRY, **about}}
    if line is not UNSET:
        shown["line"] = line
    return shown


class Scenario:
    WELL_FORMED = WELL_FORMED
    FRONTMATTER = FRONTMATTER
    ENTRY = ENTRY
    finding = staticmethod(finding)

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def write(self, path, content):
        target = self.folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))

    def path(self, name):
        return os.path.join(str(self.folder), name)

    def read(self):
        """Call ReadTestFile with the path `tests/main/entry-point.plain`, its text and the folder as TemplateDirs."""
        text = (self.folder / ENTRY).read_bytes().decode("utf-8")
        return read_test_file(ENTRY, text, [str(self.folder)])

    def read_text_of(self, text):
        self.write(ENTRY, text)
        return self.read()

    # -- the blocks a scenario shows

    def check_findings(self, result, expected):
        """A `findings` block: exactly the findings shown, in any order, each as often as shown."""

        def key(name, fields, about):
            return json.dumps([name, fields, about], sort_keys=True)

        remaining = list(result.findings)
        for each in expected:
            wanted = key(each["name"], each["fields"], each["about"])
            for candidate in remaining:
                fields = {k: v for k, v in candidate.fields.items() if k not in FROM_FIELDS}
                if key(candidate.name, fields, candidate.about) != wanted:
                    continue
                if "line" in each and candidate.line != each["line"]:
                    continue
                remaining.remove(candidate)
                break
            else:
                raise AssertionError(
                    f"no finding {each}; findings are {[(f.name, f.fields, f.about, f.line) for f in result.findings]}"
                )
        assert not remaining, [(f.name, f.fields, f.about, f.line) for f in remaining]

    def check_part(self, result, part, expected, exact=False):
        """A `conformance tests` or `acceptance tests` block: that part of the result, `null` where the file has not it."""
        actual = getattr(result, part.replace(" ", "_"))
        if expected is None:
            assert actual is None
        elif exact:
            assert actual == expected
        else:
            assert holds(actual, expected), (actual, expected)

    def check_result(self, result, expected, exact=False):
        """A `result` block: parts of the call's result, these parts and no others when `exact`."""
        if exact:
            parts = {name for name in result.__dataclass_fields__ if getattr(result, name) is not None}
            assert parts == {key.replace(" ", "_") for key in expected}
        for key, value in expected.items():
            actual = getattr(result, key.replace(" ", "_"))
            assert (actual == value) if exact else holds(actual, value), (key, actual, value)


def holds(actual, expected):
    """Each part shown holds the value shown, and a list holds as many entries as shown."""
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(k in actual and holds(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return isinstance(actual, list) and len(actual) == len(expected) and all(holds(a, e) for a, e in zip(actual, expected))
    return actual == expected


@pytest.fixture
def scenario(tmp_path: Path) -> Scenario:
    return Scenario(tmp_path)
