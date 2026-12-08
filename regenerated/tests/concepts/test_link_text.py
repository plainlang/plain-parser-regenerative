# conformance tests of module-items:link-text
from plain_parser import read_module

MAIN = """{% assign b = "a`b" %}{% assign e = "" %}
***implementation reqs***

- :Implementation: is built from this module alone.
- See [](empty.md), [a <b>c</b>](html.md) and [design
  notes](lines.md).
- See [note`s](tick.md).
- See [note\\`s](escaped.md), [**notes**][s] and [`notes`](code.md).
- See [](https://example.com/notes.md).
- See [{{ b | code_variable }}](tick-value.md) and [{{ e | code_variable }}](empty-value.md).

***functional specs***

# entry-point
:Implementation: has an entry point.

[s]: strong.md
"""


# conformance scenario not-plain-texts of module-items:link-text
def test_not_plain_texts(tmp_path):
    res = read_module(str(tmp_path / "main.plain"), MAIN, [str(tmp_path)])
    sec = "implementation reqs"

    def plain(target, item):
        return (
            "link-text-empty-or-not-plain",
            {"target": target},
            {"file": "main.plain", "section": sec, "item": item},
        )

    exp = [
        plain("empty.md", 2),
        plain("lines.md", 2),
        plain("tick.md", 3),
        plain("escaped.md", 4),
        plain("strong.md", 4),
        plain("code.md", 4),
        plain("https://example.com/notes.md", 5),
        (
            "link-not-relative",
            {"text": "", "target": "https://example.com/notes.md"},
            {"file": "main.plain", "section": sec, "item": 5},
        ),
        plain("tick-value.md", 6),
        plain("empty-value.md", 6),
    ]
    got = [(x.name, x.fields, x.about) for x in res.findings]
    key = lambda t: repr(sorted(t[1].items())) + t[0] + repr(sorted(t[2].items()))
    assert sorted(got, key=key) == sorted(exp, key=key), f"expected {exp}, got {got}"
