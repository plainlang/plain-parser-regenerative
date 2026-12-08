# conformance tests of project:test-file-requirement
from plain_parser import read_project

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


def _run(tmp_path, files):
    for name, text in files.items():
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    dirs = [str(tmp_path)]
    res = read_project(
        str(tmp_path / "main.plain"), dirs, [str(tmp_path / "tests")], True, False
    )
    return res, dirs


def _finds(res):
    return sorted(((f.name, f.fields, f.about) for f in res.findings), key=repr)


# conformance scenario empty-file-satisfies of project:test-file-requirement
def test_empty_file_satisfies(tmp_path):
    res, _ = _run(
        tmp_path,
        {
            "main.plain": WF,
            "tests/main/entry-point.plain": "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n***acceptance tests***\n",
        },
    )
    assert [m["name"] for m in res.modules] == ["main"], res.modules
    assert res.test_files == [
        {"name": "tests/main/entry-point.plain", "module": "main", "func_id": "entry-point"}
    ], res.test_files
    assert res.resources == {}, res.resources
    assert res.findings == [], res.findings


# conformance scenario every-missing-file of project:test-file-requirement
def test_every_missing_file(tmp_path):
    files = {
        "main.plain": "---\nrequires:\n  - base\n---\n***implementation reqs***\n\n- :Implementation: is built from this module alone, see [notes](a.md) and [notes](b.md).\n\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
        "base.plain": "***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n***functional specs***\n\n# base-step\n:Implementation: does the base step.\n\n# base-check\n:Implementation: checks the base step.\n",
        "a.md": "A.\n",
        "b.md": "B.\n",
        "tests/t.plain": "---\nmodule: main\nfunc_id: [entry-point]\n---\n\n***conformance tests***\n\n# runs\nIt runs.\n\n***acceptance tests***\n",
        "tests/base/base-check.plain": "---\nmodule: base\nfunc_id: base-check\n---\n\n***conformance tests***\n\n# checks\nIt checks.\n",
    }
    res, _ = _run(tmp_path, files)
    fsp = {"section": "functional specs"}
    exp = [
        ("functionality-without-test-file", {}, {"file": "base.plain", **fsp, "func_id": "base-step"}),
        ("functionality-without-test-file", {}, {"file": "main.plain", **fsp, "func_id": "entry-point"}),
        ("test-file-empty-frontmatter-key", {"key": "func_id"}, {"file": "tests/t.plain"}),
        ("missing-test-file-section", {"heading": "acceptance tests"}, {"file": "tests/base/base-check.plain"}),
        ("same-link-text-for-two-files", {"text": "notes", "target": "a.md"}, {"file": "main.plain"}),
        ("same-link-text-for-two-files", {"text": "notes", "target": "b.md"}, {"file": "main.plain"}),
    ]
    got = _finds(res)
    assert got == sorted(exp, key=repr), f"expected {exp}, got {got}"


# acceptance scenario walk-fault-hides-test-files of project:test-file-requirement
def test_walk_fault_hides_test_files(tmp_path):
    files = {
        "main.plain": "---\nimport:\n  - common\nrequires:\n  - base\n---\n" + WF,
        "common.plain": "***implementation reqs***\n\n- :Implementation: follows the common rule, see [notes](notes.md).\n",
        "tests/t.plain": "---\nmodule: main\nfunc_id: nope\n---\n\n***conformance tests***\n\n# runs\nIt reads [the notes](gone.md).\n\n***acceptance tests***\n",
    }
    res, dirs = _run(tmp_path, files)
    exp = [
        ("module-not-found", {"module": "base"}, {"file": "main.plain"}),
        (
            "link-target-not-found",
            {"target": "notes.md", "directories": dirs},
            {"file": "common.plain", "section": "implementation reqs", "item": 1},
        ),
    ]
    got = _finds(res)
    assert got == sorted(exp, key=repr), f"expected {exp}, got {got}"
