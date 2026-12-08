# conformance tests of project:scenario-merge
from plain_parser import read_project

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""

A = """---
module: main
func_id: entry-point
---

***conformance tests***

# runs
It runs.

***acceptance tests***
"""


def _run(tmp_path, b):
    for name, text in {"main.plain": WF, "tests/a.plain": A, "tests/b.plain": b}.items():
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    res = read_project(
        str(tmp_path / "main.plain"), [str(tmp_path)], [str(tmp_path / "tests")], False, False
    )
    return sorted(((f.name, f.fields, f.about) for f in res.findings), key=repr)


def _dup(section):
    return (
        "duplicate-scenario-id-across-files",
        {"module": "main", "func_id": "entry-point", "first_file": "tests/a.plain"},
        {"file": "tests/b.plain", "section": section, "scenario_id": "runs"},
    )


# conformance scenario duplicate-across-files of project:scenario-merge
def test_duplicate_across_files(tmp_path):
    b = """---
module: main
func_id: entry-point
---

***conformance tests***

# runs
It runs each :Task:.

***acceptance tests***
"""
    exp = [
        _dup("conformance tests"),
        (
            "undefined-concept-in-scenario",
            {"concept": ":Task:", "module": "main"},
            {"file": "tests/b.plain", "section": "conformance tests", "scenario_id": "runs"},
        ),
    ]
    got = _run(tmp_path, b)
    assert got == sorted(exp, key=repr), f"expected {exp}, got {got}"


# conformance scenario duplicate-across-sections of project:scenario-merge
def test_duplicate_across_sections(tmp_path):
    b = """---
module: main
func_id: entry-point
---

***conformance tests***

***acceptance tests***

# runs
It runs again.
"""
    exp = [_dup("acceptance tests")]
    got = _run(tmp_path, b)
    assert got == exp, f"expected {exp}, got {got}"
