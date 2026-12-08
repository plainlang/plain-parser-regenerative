# conformance tests of project:test-file-binding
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
    return read_project(
        str(tmp_path / "main.plain"), [str(tmp_path)], [str(tmp_path / "tests")], False, False
    )


def _f(res):
    return sorted(
        ((f.name, f.fields, f.about) for f in res.findings), key=repr
    )


# conformance scenario binds-to-required-module of project:test-file-binding
def test_binds_to_required_module(tmp_path):
    res = _run(tmp_path, {
        "main.plain": "---\nrequires:\n  - lib/base\n---\n" + WF,
        "lib/base.plain": """***implementation reqs***

- :Implementation: follows the base rule.

***functional specs***

# base-step
:Implementation: does the base step.
""",
        "tests/base/base-step.plain": """---
module: lib/base
func_id: base-step
---

***conformance tests***

# runs
It runs.

***acceptance tests***
""",
    })
    assert _f(res) == [], res.findings
    assert [m["name"] for m in res.modules] == ["lib/base", "main"], res.modules
    fs = res.modules[0]["tree"]["functional specs"]
    assert len(fs) == 1 and fs[0]["id"] == "base-step", fs
    assert [(s["id"], s["text"]) for s in fs[0]["conformance_tests"]] == [("runs", "It runs.")], fs
    assert res.test_files == [
        {"name": "tests/base/base-step.plain", "module": "lib/base", "func_id": "base-step"}
    ], res.test_files
    assert res.resources == {}, res.resources


# conformance scenario other-module-passed-over of project:test-file-binding
def test_other_module_passed_over(tmp_path):
    res = _run(tmp_path, {
        "main.plain": WF,
        "tests/other/step.plain": "---\nmodule: other\nfunc_id: step\n---\nNot read {% if %}.\n",
    })
    assert _f(res) == [], res.findings
    assert [m["name"] for m in res.modules] == ["main"], res.modules
    assert res.test_files == [], res.test_files
    assert res.resources == {}, res.resources


# conformance scenario other-module-extra-key of project:test-file-binding
def test_other_module_extra_key(tmp_path):
    res = _run(tmp_path, {
        "main.plain": WF,
        "tests/other/step.plain": "---\nmodule: other\nfunc_id: step\nowner: someone\n---\nNot read.\n",
    })
    assert _f(res) == [
        ("test-file-unknown-frontmatter-key", {"key": "owner"}, {"file": "tests/other/step.plain"})
    ], res.findings


# conformance scenario func-id-not-string of project:test-file-binding
def test_func_id_not_string(tmp_path):
    res = _run(tmp_path, {
        "main.plain": WF,
        "tests/main/entry-point.plain": """---
module: main
func_id: 5
---

***conformance tests***

# runs
It runs.

***acceptance tests***
""",
    })
    assert _f(res) == [
        (
            "test-file-for-missing-functionality",
            {"file": "tests/main/entry-point.plain", "module": "main", "func_id": "5"},
            {"file": "tests/main/entry-point.plain"},
        )
    ], res.findings


# acceptance scenario no-tree-no-binding of project:test-file-binding
def test_no_tree_no_binding(tmp_path):
    res = _run(tmp_path, {
        "main.plain": """***implementation reqs***

- :Implementation: is built from this module alone.

Stray paragraph.

***functional specs***

# entry-point
:Implementation: has an entry point.
""",
        "tests/t.plain": """---
module: main
func_id: nope
---

***conformance tests***

# runs
It runs each :Task:.

***acceptance tests***
""",
    })
    assert _f(res) == [
        (
            "text-outside-functional-specs",
            {"raw": "Stray paragraph."},
            {"file": "main.plain", "section": "implementation reqs"},
        )
    ], res.findings
