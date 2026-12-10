"""Support for the conformance tests of the text module: the files of a scenario, the call, the block checks."""

import json
import os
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


# The names of the errors this module compares: FileErrors, FrontmatterErrors and LiquidErrors.
COMPARED = {
    "base64-data-in-plain-file", "template-not-utf8", "file-extension-not-plain", "module-not-found", "file-not-utf8",
    "frontmatter-not-yaml", "frontmatter-not-mapping", "frontmatter-value-not-list",
    "import-or-requires-item-not-module-name", "concept-list-item-not-text-or-mapping",
    "test-file-frontmatter-not-yaml", "test-file-without-module-and-func-id", "test-file-empty-frontmatter-key",
    "test-file-unknown-frontmatter-key",
    "undefined-liquid-variable", "included-template-not-found", "invalid-liquid", "liquid-render-error",
    "prohibited-character-in-value",
}


class Scenario:
    WELL_FORMED = WELL_FORMED

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def write(self, path: str, content: "str | bytes") -> None:
        target = self.folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))

    def path(self, name: str) -> str:
        return os.path.join(str(self.folder), name)

    def read(self):
        """Call ReadModule with the path and text of `main.plain` and its TemplateDirs."""
        text = (self.folder / "main.plain").read_bytes().decode("utf-8")
        template_dirs = [str(self.folder)]
        if (self.folder / "templates").is_dir():
            template_dirs.append(str(self.folder / "templates"))
        return read_module("main.plain", text, template_dirs)

    def read_text_of(self, text: str):
        self.write("main.plain", text)
        return self.read()

    # -- the blocks a scenario shows

    def check_findings(self, result, expected: list) -> None:
        """A `findings` block: exactly the findings shown, in any order, each as often as shown."""

        def shown(finding) -> str:
            fields = {key: value for key, value in finding.fields.items() if key not in FROM_FIELDS}
            return json.dumps({"name": finding.name, "fields": fields, "about": finding.about}, sort_keys=True)

        wanted = [
            json.dumps(
                {"name": each["name"], "fields": each.get("fields", {}), "about": each["about"]}, sort_keys=True
            )
            for each in expected
        ]
        compared = [finding for finding in result.findings if finding.name in COMPARED]
        assert sorted(shown(finding) for finding in compared) == sorted(wanted)
        for each in expected:
            if "line" in each:
                matching = [f for f in compared if f.name == each["name"]]
                assert [f.line for f in matching] == [each["line"]]

    def check_text(self, result, expected: str) -> None:
        """A `text` block: the lines match, spaces and tabs at the end of a line aside."""
        assert result.text is not None

        def trimmed(text: str) -> list:
            return [line.rstrip(" \t") for line in text.split("\n")]

        assert trimmed(result.text) == trimmed(expected)

    def check_frontmatter(self, result, expected: dict) -> None:
        assert result.frontmatter == expected

    def check_included_templates(self, result, expected: dict) -> None:
        assert result.included_templates == expected

    def check_code_variables(self, result, expected: list) -> None:
        """A `code variables` block: these parts and no others, the placeholder aside."""
        assert result.code_variables is not None
        assert len(result.code_variables) == len(expected)
        for entry, wanted in zip(result.code_variables, expected):
            assert set(entry) - {"placeholder"} == set(wanted)
            assert {key: entry[key] for key in wanted} == wanted


@pytest.fixture
def scenario(tmp_path: Path) -> Scenario:
    return Scenario(tmp_path)
