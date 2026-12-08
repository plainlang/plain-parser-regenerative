# conformance tests of module-items:definition-items
from plain_parser import read_module

MAIN = """{% assign n = "Bad name" %}
***definitions***

- :{{ n | code_variable }}: is a unit of work.

- <Task>,:My Job:,
  :Tâche: are units of work.
  - :Not checked: is a second definition.

***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
""".replace("<Task>", ":Task:")


# conformance scenario names-not-concept-tokens of module-items:definition-items
def test_names_not_concept_tokens(tmp_path):
    res = read_module(str(tmp_path / "main.plain"), MAIN, [str(tmp_path)])

    def f(c, item):
        return (
            "invalid-concept-name",
            {"candidate": c},
            {"file": "main.plain", "section": "definitions", "item": item},
        )

    exp = [f(":Bad name:", 1), f(":My Job:", 2), f(":Tâche:", 2)]
    got = [(x.name, x.fields, x.about) for x in res.findings]
    assert sorted(got, key=repr) == sorted(exp, key=repr), f"expected {exp}, got {got}"
