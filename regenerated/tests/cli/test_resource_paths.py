# conformance tests of project:resource-paths
import os

from plain_parser import read_project

WF = (
    "***implementation reqs***\n\n- :Implementation: is built from this module alone, see [notes](%s).\n"
    "\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
)


def _w(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def _check(res, resources):
    assert res.findings == [], res.findings
    assert [m["name"] for m in res.modules] == ["main"], res.modules
    assert res.test_files == [], res.test_files
    assert res.resources == {k: {"path": v} for k, v in resources.items()}, res.resources


# conformance scenario file-in-sibling-template-dir of project:resource-paths
def test_file_in_sibling_template_dir(tmp_path):
    _w(tmp_path / "project/main.plain", WF % "notes.md")
    _w(tmp_path / "real-shared/notes.md", "Notes.\n")
    os.symlink(tmp_path / "real-shared", tmp_path / "shared")
    res = read_project(
        str(tmp_path / "project/main.plain"),
        [str(tmp_path / "project"), str(tmp_path / "shared")],
        [str(tmp_path / "project/tests")],
        False,
        False,
    )
    _check(res, {"notes.md": "../shared/notes.md"})


# conformance scenario parent-segment-cancelled of project:resource-paths
def test_parent_segment_cancelled(tmp_path):
    _w(tmp_path / "main.plain", WF % "../shared/notes.md")
    _w(tmp_path / "shared/notes.md", "Notes.\n")
    _w(tmp_path / "templates/readme.md", "Templates.\n")
    res = read_project(
        str(tmp_path / "main.plain"),
        [str(tmp_path), str(tmp_path / "templates")],
        [str(tmp_path / "tests")],
        False,
        False,
    )
    _check(res, {"../shared/notes.md": "shared/notes.md"})


# conformance scenario first-directory-wins of project:resource-paths
def test_first_directory_wins(tmp_path):
    _w(tmp_path / "main.plain", WF % "notes.md")
    _w(tmp_path / "notes.md", "Notes.\n")
    _w(tmp_path / "templates/notes.md", "Template notes.\n")
    res = read_project(
        str(tmp_path / "main.plain"),
        [str(tmp_path), str(tmp_path / "templates")],
        [str(tmp_path / "tests")],
        False,
        False,
    )
    _check(res, {"notes.md": "notes.md"})
