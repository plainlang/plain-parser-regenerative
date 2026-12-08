# conformance tests of module-items:link-clean-form
from plain_parser import read_module

MAIN = """***implementation reqs***

- :Implementation: is built from this module alone.
- See [notes](docs/..) and [notes](./notes.md).
- See [notes](docs//notes.md) and [notes](docs/../notes.md).
- See [shared](../shared/notes.md) and [here](.).
- See [spec](./spec.plain).

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


# conformance scenario unclean-targets of module-items:link-clean-form
def test_unclean_targets(tmp_path):
    (tmp_path / "main.plain").write_text(MAIN)
    res = read_module(str(tmp_path / "main.plain"), MAIN, [str(tmp_path)])
    sec = "implementation reqs"

    def about(item):
        return {"file": "main.plain", "section": sec, "item": item}

    def unclean(target, clean, item):
        return (
            "link-target-path-not-simplified",
            {"target": target, "clean": clean},
            about(item),
        )

    exp = [
        unclean("docs/..", ".", 2),
        unclean("./notes.md", "notes.md", 2),
        unclean("docs//notes.md", "docs/notes.md", 3),
        unclean("docs/../notes.md", "notes.md", 3),
        unclean("./spec.plain", "spec.plain", 5),
        ("link-to-plain-file", {"target": "./spec.plain"}, about(5)),
    ]
    got = [(x.name, x.fields, x.about) for x in res.findings]
    key = lambda t: repr(sorted(t[1].items())) + t[0] + repr(sorted(t[2].items()))
    assert sorted(got, key=key) == sorted(exp, key=key), f"expected {exp}, got {got}"
