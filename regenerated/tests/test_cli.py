"""Unit tests of the command line: the commands, the options, the config file and what each prints."""

import json

import pytest

from plain_parser.cli import main


def test_help_prints_usage_and_exits_with_0(command):
    code, out, err = command("cli/plain", "--help")
    assert code == 0 and b"parse" in out and b"check" in out and err == ""


def test_the_arguments_of_the_process_are_read_when_none_are_given(monkeypatch, capsysbinary):
    from conftest import DATA

    monkeypatch.chdir(DATA / "cli/plain")
    monkeypatch.setattr("sys.argv", ["plain-parser", "check", "main.plain"])
    assert main() == 0
    assert capsysbinary.readouterr().out == b"main.plain: OK\n"


def test_an_abbreviated_option_is_a_usage_error(command):
    code, out, err = command("cli/plain", "parse", "main.plain", "--tests", "tests")
    assert code == 2 and out == b"" and "--tests" in err


def test_a_plain_file_that_does_not_exist_is_reported_under_the_path_as_given(command):
    code, out, err = command("cli/plain", "parse", "nested/../gone.plain")
    document = json.loads(out)
    (finding,) = document["findings"]
    assert code == 1 and err == ""
    assert (finding["name"], finding["fields"], finding["about"]) == (
        "module-not-found",
        {"module": "nested/../gone.plain"},
        {"file": "gone.plain"},
    )


def test_a_directory_named_like_a_module_is_no_entry_module(command):
    code, out, _ = command("cli/dir-named-module", "parse", "proj/only.plain")
    assert code == 1 and json.loads(out)["findings"][0]["name"] == "module-not-found"


def test_a_file_without_the_plain_suffix_is_reported_by_its_extension(command):
    code, out, _ = command("cli/plain", "parse", "main.txt")
    (finding,) = json.loads(out)["findings"]
    assert (code, finding["name"], finding["fields"]) == (1, "file-extension-not-plain", {"suffix": ".txt"})


def test_findings_are_sorted_by_printed_file_then_by_line_and_the_file_is_where_it_was_found(command):
    code, out, err = command("cli/two-files", "check", "main.plain")
    assert (code, out) == (1, b"")
    printed = [line.split(": ", 1)[0] for line in err.splitlines() if not line.startswith(" ")]
    assert printed == ["B.plain:3", "a.plain:3"]


def test_a_directory_of_the_config_file_is_the_base_of_its_relative_paths(command):
    code, out, err = command("cli/template-sibling", "check", "proj/main.plain")
    assert code == 1 and out == b""
    assert err.splitlines()[0].startswith("lib/base.plain:")


def test_a_tests_folder_of_the_config_file_is_taken_from_the_directory_of_the_config_file(command):
    code, out, _ = command("cli/tests-in-config-dir", "parse", "proj/main.plain")
    document = json.loads(out)
    assert code == 1
    assert [finding["name"] for finding in document["findings"]] == ["undefined-concept-in-scenario"]
    assert document["findings"][0]["about"]["file"] == "tests/main/entry-point.plain"


def test_an_ok_check_prints_the_file_argument_as_given(command):
    code, out, err = command("cli/plain", "check", "./nested/../main.plain")
    assert (code, out, err) == (0, b"./nested/../main.plain: OK\n", "")


@pytest.mark.parametrize("config", ['tests-folder: []\nconformance-tests-script: run.sh\n'])
def test_an_empty_list_of_tests_folders_is_none(tmp_path, monkeypatch, capsys, config):
    (tmp_path / "main.plain").write_text(
        "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
    )
    (tmp_path / "config.yaml").write_text(config)
    monkeypatch.chdir(tmp_path)
    assert main(["parse", "main.plain"]) == 2
    assert capsys.readouterr().err.rstrip("\n").endswith("[conformance-script-without-tests-folder]")
