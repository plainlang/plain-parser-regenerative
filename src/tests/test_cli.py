import json

import pytest

from plain_parser import cli

MODULE = "***implementation reqs***\n\n- Use Python.\n\n***functional specs***\n\n# do-it\nIt works.\n"


def test_check_returns_zero_and_prints_ok(tmp_path, monkeypatch, capsys):
    (tmp_path / "app.plain").write_text(MODULE)
    monkeypatch.chdir(tmp_path)
    assert cli.main(["check", "app.plain"]) == 0
    assert capsys.readouterr().out == "app.plain: OK\n"


def test_missing_template_is_reported_as_an_error(tmp_path, monkeypatch, capsys):
    (tmp_path / "app.plain").write_text(MODULE.replace("It works.", '{% include "nope.plain" %}'))
    monkeypatch.chdir(tmp_path)
    assert cli.main(["check", "app.plain"]) == 1
    captured = capsys.readouterr()
    assert captured.out == "" and captured.err.startswith("Error: ") and "nope.plain" in captured.err


def test_version_raises_system_exit(capsys):
    with pytest.raises(SystemExit) as stop:
        cli.main(["--version"])
    assert stop.value.code == 0
    assert capsys.readouterr().out.startswith("plain-parser ")


def test_usage_error_raises_system_exit(capsys):
    with pytest.raises(SystemExit) as stop:
        cli.main(["check"])
    assert stop.value.code == 2


def test_empty_config_file_and_option_before_the_file(tmp_path, monkeypatch, capsys):
    (tmp_path / "app.plain").write_text(MODULE)
    (tmp_path / "config.yaml").write_text("")
    monkeypatch.chdir(tmp_path)
    assert cli.main(["check", "--tests-folder", "tests", "app.plain"]) == 0


def test_config_file_that_is_a_list_is_a_usage_error(tmp_path, monkeypatch, capsys):
    (tmp_path / "app.plain").write_text(MODULE)
    (tmp_path / "config.yaml").write_text("- a\n- b\n")
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as stop:
        cli.main(["check", "app.plain"])
    assert stop.value.code == 2


def test_interrupt_gives_exit_code_130(tmp_path, monkeypatch):
    (tmp_path / "app.plain").write_text(MODULE)
    monkeypatch.chdir(tmp_path)

    def interrupt(settings):
        raise KeyboardInterrupt

    monkeypatch.setattr(cli, "parse", interrupt)
    assert cli.main(["parse", "app.plain"]) == 130


def test_resource_in_a_parent_folder(tmp_path, monkeypatch, capsysbinary):
    (tmp_path / "specs").mkdir()
    (tmp_path / "notes.md").write_text("Notes.")
    (tmp_path / "specs" / "app.plain").write_text(MODULE.replace("It works.", "See [the notes](../notes.md)."))
    monkeypatch.chdir(tmp_path)
    assert cli.main(["parse", "specs/app.plain"]) == 0
    assert json.loads(capsysbinary.readouterr().out)["resources"] == {"../notes.md": "../notes.md"}
