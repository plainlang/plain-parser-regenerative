# conformance tests of project:scenario-concepts
from plain_parser import read_project

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


def run(tmp_path, files):
    for name, text in files.items():
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text.replace("<Task>", ":Task:").replace("<Shelf>", ":Shelf:").replace("<Gadget>", ":Gadget:"))
    dirs = [str(tmp_path)]
    res = read_project(str(tmp_path / "main.plain"), dirs, [str(tmp_path / "tests")], False, False)
    return res, dirs


def finds(res):
    return sorted(((f.name, f.fields, f.about) for f in res.findings), key=repr)


TF = "tests/main/entry-point.plain"


# conformance scenario received-concept-in-scenario of project:scenario-concepts
def test_received_concept_in_scenario(tmp_path):
    res, _ = run(
        tmp_path,
        {
            "main.plain": "---\nrequires:\n  - base\n---\n" + WF,
            "base.plain": """---
exported_concepts:
  - "<Task>"
---
***definitions***

- <Task> is a unit of work.

***implementation reqs***

- :Implementation: follows the base rule.

***functional specs***

# base-step
:Implementation: does the base step for each <Task>.
""",
            TF: "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n# runs\nIt runs each <Task>.\n\n***acceptance tests***\n",
        },
    )
    assert res.findings == [], res.findings
    assert [m["name"] for m in res.modules] == ["base", "main"], res.modules
    assert res.test_files == [{"name": TF, "module": "main", "func_id": "entry-point"}], res.test_files
    assert res.resources == {}, res.resources


# conformance scenario undefined-concept-in-scenario of project:scenario-concepts
def test_undefined_concept_in_scenario(tmp_path):
    res, _ = run(
        tmp_path,
        {
            "main.plain": WF,
            TF: "---\nmodule: main\nfunc_id: entry-point\nowner: someone\n---\n\n***conformance tests***\n\n# runs\nIt puts each <Task> on a <Shelf>, one <Task> at a time.\n\n***acceptance tests***\n\n# fails\nIt fails each <Task>.\n",
        },
    )

    def u(c, sec, sid):
        return ("undefined-concept-in-scenario", {"concept": c, "module": "main"},
                {"file": TF, "section": sec, "scenario_id": sid})

    exp = [
        u(":Task:", "conformance tests", "runs"),
        u(":Shelf:", "conformance tests", "runs"),
        u(":Task:", "acceptance tests", "fails"),
        ("test-file-unknown-frontmatter-key", {"key": "owner"}, {"file": TF}),
    ]
    assert finds(res) == sorted(exp, key=repr), (finds(res), exp)


# conformance scenario concept-of-another-module of project:scenario-concepts
def test_concept_of_another_module(tmp_path):
    res, dirs = run(
        tmp_path,
        {
            "main.plain": """---
requires:
  - base
---
***definitions***

- <Task> is a unit of work.

***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point that runs each <Task>.
""",
            "base.plain": """***implementation reqs***

- :Implementation: follows the base rule.

***functional specs***

# base-step
:Implementation: does the base step.
""",
            "tests/base/base-step.plain": "---\nmodule: base\nfunc_id: base-step\n---\n\n***conformance tests***\n\n# runs\nIt runs each <Task>.\n\n***acceptance tests***\n",
            "tests/u.plain": "---\nmodule: main\nfunc_id: nope\n---\n\n***conformance tests***\n\n# uses\nIt uses each <Gadget>, see [the guide](gone.md).\n\n***acceptance tests***\n",
        },
    )
    sec = {"section": "conformance tests", "scenario_id": "uses"}
    exp = [
        ("undefined-concept-in-scenario", {"concept": ":Task:", "module": "base"},
         {"file": "tests/base/base-step.plain", "section": "conformance tests", "scenario_id": "runs"}),
        ("test-file-for-missing-functionality",
         {"file": "tests/u.plain", "module": "main", "func_id": "nope"}, {"file": "tests/u.plain"}),
        ("undefined-concept-in-scenario", {"concept": ":Gadget:", "module": "main"},
         {"file": "tests/u.plain", **sec}),
        ("link-target-not-found",
         {"target": "gone.md", "directories": dirs, "file": "tests/u.plain", "scenario_id": "uses"},
         {"file": "tests/u.plain", **sec}),
    ]
    assert finds(res) == sorted(exp, key=repr), (finds(res), exp)


# acceptance scenario no-concept-findings-no-scenario-concepts of project:scenario-concepts
def test_no_concept_findings_no_scenario_concepts(tmp_path):
    res, _ = run(
        tmp_path,
        {
            "main.plain": "---\nimport:\n  - glossary\n---\n" + WF,
            "tests/u.plain": "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n# uses\nIt uses each <Task>.\n\n***acceptance tests***\n",
        },
    )
    exp = [("module-not-found", {"module": "glossary"}, {"file": "main.plain"})]
    assert finds(res) == exp, (finds(res), exp)
