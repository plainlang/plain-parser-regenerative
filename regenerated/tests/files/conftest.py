"""Support for the conformance tests of the files module: the files of a scenario, the ReadProject call, the blocks."""

import json
import os
from pathlib import Path

import pytest

from plain_parser import read_project

WELL_FORMED = (
    "***implementation reqs***\n"
    "\n"
    "- :Implementation: is built from this module alone.\n"
    "\n"
    "***functional specs***\n"
    "\n"
    "# entry-point\n"
    ":Implementation: has an entry point.\n"
)

# The fields a topic file marks `from`: a library or the machine writes them, no scenario shows them.
FROM_FIELDS = {"yaml_error", "engine_message", "decode_error", "line", "column"}

UNSET = object()


def finding(name, fields=None, line=UNSET, file="main.plain", **about):
    """A finding a scenario shows: its name, fields and about, and its line where the scenario shows one."""
    shown = {"name": name, "fields": fields or {}, "about": {"file": file, **about}}
    if line is not UNSET:
        shown["line"] = line
    return shown


class Scenario:
    WELL_FORMED = WELL_FORMED
    finding = staticmethod(finding)

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def write(self, path, content):
        target = self.folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))

    def path(self, name):
        return os.path.join(str(self.folder), name)

    def dirs(self, *names):
        """The directories of TemplateDirs a scenario names, relative to its folder."""
        return [str(self.folder / name) if name != "." else str(self.folder) for name in names]

    def project(self, path="main.plain", dirs=None, tests=(), require=False, load=False):
        """Call ReadProject with the path, TemplateDirs, no TestsFolders, no test plain file required, no file loaded."""
        if dirs is None:
            dirs = [str(self.folder)] + ([str(self.folder / "templates")] if (self.folder / "templates").is_dir() else [])
        return read_project(path, dirs, [str(self.folder / name) for name in tests], require, load)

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

    def check_modules(self, result, expected):
        """A `modules` block: `null` where the project has no `modules`."""
        if expected is None:
            assert result.modules is None
        else:
            assert holds(result.modules, expected), (result.modules, expected)

    def check_result(self, result, expected, entry_parts=None):
        """A `result` block holding these parts and no others of the result, and of each entry of `modules`."""
        parts = {name for name in result.__dataclass_fields__ if getattr(result, name) is not None}
        assert parts == {key.replace(" ", "_") for key in expected}
        for key, value in expected.items():
            actual = getattr(result, key.replace(" ", "_"))
            if key == "modules":
                assert [set(module) for module in actual] == [set(entry) for entry in value]
            assert holds(actual, value) if key != "findings" else actual == value, (key, actual, value)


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
