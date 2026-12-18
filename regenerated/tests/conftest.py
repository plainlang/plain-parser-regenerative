"""Support for the unit tests: reading a module or a test plain file that lives under tests/data."""

from pathlib import Path

import pytest

from plain_parser import read_module, read_project, read_test_file
from plain_parser.cli import main

DATA = Path(__file__).parent / "data"
TEST_FILE = "tests/main/entry-point.plain"


@pytest.fixture
def read():
    """Read `main.plain` of a data folder, the folder being its first template directory."""

    def read_case(case: str):
        folder = DATA / case
        text = (folder / "main.plain").read_bytes().decode("utf-8")
        return read_module("main.plain", text, [str(folder)])

    return read_case


@pytest.fixture
def read_test():
    """Read `tests/main/entry-point.plain` of a data folder, the folder being its template directory."""

    def read_case(case: str):
        folder = DATA / case
        text = (folder / TEST_FILE).read_bytes().decode("utf-8")
        return read_test_file(TEST_FILE, text, [str(folder)])

    return read_case


@pytest.fixture
def project():
    """Read a project whose entry path is `path`, its TemplateDirs the folders of a data folder, in the order given."""

    def read_case(path: str, *folders: str):
        return read_project(path, [str(DATA / folder) for folder in folders], [], False, False)

    return read_case


@pytest.fixture
def command(monkeypatch, capsysbinary):
    """Run `main` in a data folder: gives the exit code, what it printed on standard output and on standard error."""

    def run(case: str, *arguments: str):
        monkeypatch.chdir(DATA / case)
        code = main(list(arguments))
        printed = capsysbinary.readouterr()
        return code, printed.out, printed.err.decode("utf-8")

    return run


@pytest.fixture
def project_in(monkeypatch):
    """Read a project from inside a data folder: the paths given are relative to it."""

    def read_case(case: str, path: str = "main.plain", dirs=None, tests=(), require=False, load=False):
        monkeypatch.chdir(DATA / case)
        return read_project(path, list(dirs) if dirs is not None else ["."], list(tests), require, load)

    return read_case


def shown(finding) -> tuple:
    """A finding as the unit tests compare it: name, fields without what a library writes, and about."""
    library = {"engine_message", "yaml_error", "decode_error", "line", "column"}
    fields = {key: value for key, value in finding.fields.items() if key not in library}
    return finding.name, fields, finding.about
