"""Support for the conformance tests of the project module: the files of a scenario, the ReadProject call, the blocks."""

import json
import os
import re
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


def concepts(text):
    """A name in angle brackets that starts with a capital letter stands for that name between colons."""
    return re.sub(r"<([A-Z][^<>\n]*)>", r":\1:", text)


def convert(value):
    """In a labelled block, a name in angle brackets is read in each value once the block is read as YAML."""
    if isinstance(value, str):
        return concepts(value)
    if isinstance(value, list):
        return [convert(each) for each in value]
    if isinstance(value, dict):
        return {key: convert(each) for key, each in value.items()}
    return value


class Scenario:
    WELL_FORMED = WELL_FORMED
    finding = staticmethod(finding)
    concepts = staticmethod(concepts)

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def write(self, path, content):
        """Write a file a scenario shows; a name in angle brackets that starts with a capital letter is read first."""
        target = self.folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, str):
            content = concepts(content).encode("utf-8")
        target.write_bytes(content)

    def write_all(self, files):
        for path, content in files.items():
            self.write(path, content)

    def path(self, name):
        return os.path.join(str(self.folder), name)

    def dirs(self, *names):
        """The directories of TemplateDirs a scenario names, relative to its folder."""
        return [str(self.folder / name) if name != "." else str(self.folder) for name in names]

    def project(self, path="main.plain", dirs=None, tests=(), require=False, load=False):
        """Call ReadProject from the folder holding the files, the paths relative to it, no test plain file required
        and no linked file loaded unless the scenario says so."""
        if dirs is None:
            here = os.path.dirname(path) or "."
            templates = os.path.join(here, "templates")
            dirs = [here] + ([templates] if (self.folder / templates).is_dir() else [])
        self.dirs_given = list(dirs)
        return read_project(path, list(dirs), list(tests), require, load)

    def symlink(self, name, target):
        """`<name>` is a symlink to `<target>`, both taken from the folder holding the scenario's files."""
        link = self.folder / name
        link.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(str(self.folder / target), str(link))

    def real(self, name):
        return os.path.realpath(str(self.folder / name))

    # -- the blocks a scenario shows

    def check_findings(self, result, expected):
        """A `findings` block: exactly the findings shown, in any order, each as often as shown."""

        def key(name, fields, about):
            return json.dumps([name, fields, about], sort_keys=True)

        remaining = list(result.findings)
        for each in convert(expected):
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

    def check_result(self, result, expected, exact=False):
        """A `result` block: each part it shows holds the value shown, a tree compared in the parts it shows; with
        `exact`, the result holds these parts and no others."""
        if exact:
            parts = {name for name in result.__dataclass_fields__ if getattr(result, name) is not None}
            assert parts == {key.replace(" ", "_") for key in expected}
        for key, value in convert(expected).items():
            actual = getattr(result, key.replace(" ", "_"))
            assert holds(actual, value) if key != "findings" else actual == value, (key, actual, value)


def holds(actual, expected):
    """Each part shown holds the value shown, and a list holds as many entries as shown."""
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(k in actual and holds(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return isinstance(actual, list) and len(actual) == len(expected) and all(holds(a, e) for a, e in zip(actual, expected))
    return actual == expected


@pytest.fixture
def scenario(tmp_path: Path, monkeypatch) -> Scenario:
    monkeypatch.chdir(tmp_path)
    return Scenario(tmp_path)
