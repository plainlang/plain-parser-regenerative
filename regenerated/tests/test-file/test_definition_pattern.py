# conformance tests of module-items:definition-pattern
from plain_parser import read_module

MAIN1 = """{% assign d = "<Lane>" %}
{% assign n = "four" %}
***definitions***

- A board is a set
  of lanes, see [notes](notes.md).

- Kinds of work:
  - :Task: is a unit of work.

- <task> is a unit.

- {{ d | code_variable }} is one lane of a board.

- A board holds {{ n | code_variable }} lanes.

***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
""".replace("{{ d | code_variable }}", "{{ d | code_variable }}")

MAIN2 = """***definitions***

- A board is a set of lanes.

***implementation reqs***

- :Implementation: is built from this module alone.
  - It reads [notes](https://example.com/notes.md).
- It reads one module.

  It reads [plan](https://example.com/plan.md).

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


def _got(res):
    return sorted(((f.name, f.fields, f.about, f.line) for f in res.findings), key=repr)


def _exp(items):
    return sorted(items, key=lambda t: repr(t))


# conformance scenario definition-without-pattern of module-items:definition-pattern
def test_definition_without_pattern(tmp_path):
    text = MAIN1.replace("<Lane>", ":Lane:")
    res = read_module(str(tmp_path / "main.plain"), text, [str(tmp_path)])

    def f(md, item):
        return (
            "definition-not-starting-with-concept",
            {"markdown": md},
            {"file": "main.plain", "section": "definitions", "item": item},
        )

    exp = [
        f("- A board is a set\n  of lanes, see `[resource]notes`.", 1),
        f("- <task> is a unit.", 3),
        f("- A board holds four lanes.", 5),
    ]
    got = [(x.name, x.fields, x.about) for x in res.findings]
    assert sorted(got, key=repr) == _exp(exp), f"expected {exp}, got {got}"


# conformance scenario lines-of-link-and-definition-faults of module-items:definition-pattern
def test_lines_of_link_and_definition_faults(tmp_path):
    res = read_module(str(tmp_path / "main.plain"), MAIN2, [str(tmp_path)])
    imp = "implementation reqs"
    exp = [
        ("definition-not-starting-with-concept", {"markdown": "- A board is a set of lanes."},
         {"file": "main.plain", "section": "definitions", "item": 1}, 3),
        ("link-not-relative", {"text": "notes", "target": "https://example.com/notes.md"},
         {"file": "main.plain", "section": imp, "item": 1}, 8),
        ("link-not-relative", {"text": "plan", "target": "https://example.com/plan.md"},
         {"file": "main.plain", "section": imp, "item": 2}, 11),
    ]
    got = _got(res)
    assert sorted(got, key=repr) == _exp(exp), f"expected {exp}, got {got}"
