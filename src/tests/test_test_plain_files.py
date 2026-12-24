import os

import pytest

from plain_parser import project, test_plain_file
from plain_parser.exceptions import PlainSyntaxError
from plain_parser.fences import FenceTracker

HEAD = "---\nmodule: app\nfunc_id: do-it\n---\n***conformance tests***\n"
TAIL = "\n***acceptance tests***\n"
MODULE = "***implementation reqs***\n\n- Use Python.\n\n***functional specs***\n\n# do-it\nIt works.\n"


def parse(tmp_path, text, code_variables=None):
    variables = {} if code_variables is None else code_variables
    return test_plain_file.parse_test_plain_file_source(text, "tests/a.plain", [str(tmp_path)], variables)


def test_fence_tracker():
    tracker = FenceTracker()
    lines = ["text", "````", "```", "~~~", "````", "```inline``` code", "~~~ python", "x", "~~~"]
    assert [tracker.feed(line) for line in lines] == [False, True, True, True, True, False, True, True, True]
    assert not tracker.is_open


def test_second_level_heading_is_text(tmp_path):
    parsed = parse(tmp_path, HEAD + "# one\nText.\n## Details\nMore.\n" + TAIL)
    assert parsed.conformance_tests[0].text == "Text.\n## Details\nMore."


def test_code_variables_are_given_to_the_caller(tmp_path):
    (tmp_path / "t.plain").write_text("file {{ name | code_variable }}")
    variables = {}
    parsed = parse(tmp_path, HEAD + '# one\nRead {% include "t.plain", name: "a.txt" %}.\n' + TAIL, variables)
    assert parsed.conformance_tests[0].text == "Read file {{ name }}."
    assert variables == {"name": "a.txt"}


def test_error_message_has_the_line_number(tmp_path):
    with pytest.raises(PlainSyntaxError, match="line 6.*tests/a.plain"):
        parse(tmp_path, HEAD + "# Bad Id\nText.\n" + TAIL)


def test_relative_tests_folder_and_file_names(tmp_path, monkeypatch):
    (tmp_path / "specs").mkdir()
    (tmp_path / "specs" / "app.plain").write_text(MODULE)
    (tmp_path / "checks" / "b").mkdir(parents=True)
    (tmp_path / "checks" / "b" / "z.plain").write_text(HEAD + "# one\nText.\n" + TAIL)
    (tmp_path / "checks" / "a.plain").write_text(HEAD + "# two\nText.\n" + TAIL)
    (tmp_path / "checks" / "notes.md").write_text("Not a plain file.")
    monkeypatch.chdir(tmp_path)
    result = project.parse_project("app.plain", [str(tmp_path / "specs")], ["checks"], True)
    assert [entry.name for entry in result.test_plain_files] == ["../checks/a.plain", "../checks/b/z.plain"]
    assert [entry.path for entry in result.test_plain_files] == [
        os.path.join("checks", "a.plain"),
        os.path.join("checks", "b", "z.plain"),
    ]
    functionality = result.chain[0][1]["functional specs"][0]
    assert [scenario["id"] for scenario in functionality["conformance_tests"]] == ["two", "one"]
