# conformance tests of concepts:elementary-cycles
from plain_parser import read_project

TEXT = """***definitions***

- :Board: holds a :Lane:.

- :Lane:, :Card: hold a :Task:.

- :Task: sits on a :Card: on a :Board:.

***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


# conformance scenario cycles-ordered-from-earliest-concept of concepts:elementary-cycles
def test_cycles_ordered_from_earliest_concept(tmp_path):
    (tmp_path / "main.plain").write_text(TEXT)
    res = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)
    got = [(f.name, f.fields, f.about) for f in res.findings]
    exp = [(
        "circular-definitions",
        {"count": 2, "cycles": [":Board: -> :Lane: -> :Task: -> :Board:", ":Card: -> :Task: -> :Card:"]},
        {"file": "main.plain"},
    )]
    assert got == exp, f"expected {exp}, got {got}"
