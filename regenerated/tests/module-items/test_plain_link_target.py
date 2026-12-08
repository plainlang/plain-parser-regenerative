# conformance tests of module-items:plain-link-target
from plain_parser import read_module

SPEC = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""

MAIN = """***implementation reqs***

- :Implementation: is built from this module alone.
- See [spec](spec.plain) and [old](old.plain).
- See [](new.plain).

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


# conformance scenario plain-targets of module-items:plain-link-target
def test_plain_targets(tmp_path):
    (tmp_path / "spec.plain").write_text(SPEC)
    (tmp_path / "main.plain").write_text(MAIN)
    res = read_module(str(tmp_path / "main.plain"), MAIN, [str(tmp_path)])
    sec = "implementation reqs"

    def f(name, target, item):
        return (
            name,
            {"target": target},
            {"file": "main.plain", "section": sec, "item": item},
        )

    exp = [
        f("link-to-plain-file", "spec.plain", 2),
        f("link-to-plain-file", "old.plain", 2),
        f("link-to-plain-file", "new.plain", 3),
        f("link-text-empty-or-not-plain", "new.plain", 3),
    ]
    got = [(x.name, x.fields, x.about) for x in res.findings]
    key = lambda t: repr(sorted(t[1].items())) + t[0] + repr(sorted(t[2].items()))
    assert sorted(got, key=key) == sorted(exp, key=key), f"expected {exp}, got {got}"
