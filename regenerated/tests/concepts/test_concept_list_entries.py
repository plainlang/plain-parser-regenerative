# conformance tests of module-items:concept-list-entries
from plain_parser import read_module

BODY = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""

MAIN1 = """---
exported_concepts:
  - "<Task> the task"
  - Task
  - "<Task>"
  - {"<Task>": x, "<Job>": y}
  - "<task>"
  - ":Task,Job:"
required_concepts:
  - "<Board>": the board
  - <Job>
  - {}
  - |
    <Job>
  - [one]
---
***definitions***

- <Task>, <Job>, <Board> are kinds of work.

""" + BODY

MAIN2 = """---
exported_concepts:
  - "<Task> the task"
---
***definitions***

- A board is a set of lanes.

***implementation reqs***

- :Implementation: is built from this module alone.
- See [notes](https://example.com/notes.md).

***functional specs***

# entry-point
:Implementation: has an entry point.

***notes***
"""


def _got(tmp_path, text):
    text = text.replace("<Task>", ":Task:").replace("<Job>", ":Job:").replace(
        "<Board>", ":Board:"
    )
    res = read_module(str(tmp_path / "main.plain"), text, [str(tmp_path)])
    return sorted(((f.name, f.fields, f.about) for f in res.findings), key=repr)


def _c(directive, entry):
    return (
        "concept-list-item-not-one-concept",
        {"directive": directive, "entry": entry},
        {"file": "main.plain"},
    )


# conformance scenario entries-not-one-concept of module-items:concept-list-entries
def test_entries_not_one_concept(tmp_path):
    e, r = "exported_concepts", "required_concepts"
    exp = [
        _c(e, "- :Task: the task"),
        _c(e, "- Task"),
        _c(e, "- :Task:: x"),
        _c(e, "- <task>"),
        _c(e, "- :Task,Job:"),
        _c(r, "- :Board:: the board"),
        _c(r, ""),
        _c(r, "- :Job:\n"),
        ("concept-list-item-not-text-or-mapping", {"directive": r}, {"file": "main.plain"}),
    ]
    exp = sorted(exp, key=repr)
    got = _got(tmp_path, MAIN1)
    assert got == exp, f"expected {exp}, got {got}"


# acceptance scenario structure-fault-hides-links of module-items:concept-list-entries
def test_structure_fault_hides_links(tmp_path):
    exp = sorted(
        [
            (
                "unknown-section",
                {"heading": "notes"},
                {"file": "main.plain", "section": "functional specs"},
            ),
            _c("exported_concepts", "- :Task: the task"),
        ],
        key=repr,
    )
    got = _got(tmp_path, MAIN2)
    assert got == exp, f"expected {exp}, got {got}"
