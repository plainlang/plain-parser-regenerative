# conformance tests of module-items:link-checks
from plain_parser import read_module

MAIN = """{% assign d = "/srv" %}
***implementation reqs***

- :Implementation: is built from this module alone.
- See [notes](<https://example.com/notes.plain> "Notes"), [mail](mailto:a@b.c) and [docs](docs/notes.md).
- It reads [n]({{ d | code_variable }}/n.md).

***functional specs***

# entry-point
:Implementation: reads [spec](/srv/spec.md).
"""


# conformance scenario not-relative-targets of module-items:link-checks
def test_not_relative_targets(tmp_path):
    res = read_module(str(tmp_path / "main.plain"), MAIN, [str(tmp_path)])
    sec = "implementation reqs"

    def f(text, target, about):
        return ("link-not-relative", {"text": text, "target": target}, {"file": "main.plain", **about})

    exp = [
        f("notes", "https://example.com/notes.plain", {"section": sec, "item": 2}),
        f("mail", "mailto:a@b.c", {"section": sec, "item": 2}),
        f("n", "/srv/n.md", {"section": sec, "item": 3}),
        f("spec", "/srv/spec.md", {"section": "functional specs", "func_id": "entry-point"}),
    ]
    got = [(x.name, x.fields, x.about) for x in res.findings]
    key = lambda t: repr(t)
    assert sorted(got, key=key) == sorted(exp, key=key), f"expected {exp}, got {got}"
