"""Support for the conformance tests of the module-structure module: the files of a scenario, the call, the blocks."""

import json
import os
import re
from pathlib import Path

import pytest

from plain_parser import read_module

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


def finding(name, fields=None, line=UNSET, **about):
    """A finding a scenario shows: its name, fields and about, and its line where the scenario shows one."""
    shown = {"name": name, "fields": fields or {}, "about": {"file": "main.plain", **about}}
    if line is not UNSET:
        shown["line"] = line
    return shown


def concepts(text):
    """A name in angle brackets that starts with a capital letter stands for that name between colons."""
    return re.sub(r"<([A-Z][^<>\n]*)>", r":\1:", text)


class Scenario:
    WELL_FORMED = WELL_FORMED
    finding = staticmethod(finding)
    concepts = staticmethod(concepts)

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def write(self, path, content):
        target = self.folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))

    def path(self, name):
        return os.path.join(str(self.folder), name)

    def read(self):
        """Call ReadModule with the path and text of `main.plain` and its TemplateDirs."""
        text = (self.folder / "main.plain").read_bytes().decode("utf-8")
        template_dirs = [str(self.folder)]
        if (self.folder / "templates").is_dir():
            template_dirs.append(str(self.folder / "templates"))
        return read_module("main.plain", text, template_dirs)

    def read_text_of(self, text):
        self.write("main.plain", text)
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
                raise AssertionError(f"no finding {each}; findings are {[(f.name, f.fields, f.about, f.line) for f in result.findings]}")
        assert not remaining, [(f.name, f.fields, f.about, f.line) for f in remaining]

    def check_text(self, result, expected):
        """A `text` block: the lines match, spaces and tabs at the end of a line aside."""

        def trimmed(text):
            return [line.rstrip(" \t") for line in text.split("\n")]

        assert result.text is not None
        assert trimmed(result.text) == trimmed(expected)

    def check_tree(self, result, expected, section=None, exact=False):
        """A `tree` block, or a `tree, <section>` block when `section` is given."""
        if expected is None:
            assert result.tree is None
            return
        assert result.tree is not None
        actual = result.tree if section is None else result.tree[section]
        if exact:
            assert actual == expected
        else:
            assert holds(actual, expected), (actual, expected)

    def check_result(self, result, expected):
        """A `result` block: these parts and no others of the call's result."""
        parts = {name for name in result.__dataclass_fields__ if getattr(result, name) is not None}
        assert parts == {key.replace(" ", "_") for key in expected}
        for key, value in expected.items():
            actual = getattr(result, key.replace(" ", "_"))
            if key == "findings":
                assert actual == [] and value == []
            elif key == "text":
                self.check_text(result, value)
            elif key == "tree":
                assert actual == value
            elif key == "code variables":
                assert [{k: v for k, v in entry.items() if k != "placeholder"} for entry in actual] == value
            else:
                assert actual == value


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
