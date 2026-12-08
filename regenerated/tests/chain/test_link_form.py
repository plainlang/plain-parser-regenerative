# conformance tests of module-items:link-form
from plain_parser import read_module

MAIN = """***implementation reqs***

- :Implementation: is built from this module alone.
- See [notes](notes.md "Notes") and [plans](<plans.md>).
- See [notes\\_v2](notes-v2.md), [old\\]v2](old.md), [mine](my\\_notes.md), [a &amp; b](a.md) and [n]( n.md ).
- See [guide](<./guide.md>).
- See [draft][d\\]].

***functional specs***

# entry-point
:Implementation: has an entry point, see [ref][r].

[r]: ref.md
[d\\]]: draft.md
"""

SEC = "implementation reqs"


def lr(text, target):
    return {"text": text, "target": target}


# conformance scenario reference-style-only-fails of module-items:link-form
def test_reference_style_only_fails(tmp_path):
    (tmp_path / "main.plain").write_text(MAIN)
    res = read_module(str(tmp_path / "main.plain"), MAIN, [str(tmp_path)])
    f = {"file": "main.plain"}
    exp = [
        (
            "link-target-path-not-simplified",
            {"target": "./guide.md", "clean": "guide.md"},
            {**f, "section": SEC, "item": 4},
        ),
        (
            "link-in-unsupported-form",
            lr("draft", "draft.md"),
            {**f, "section": SEC, "item": 5},
        ),
        (
            "link-in-unsupported-form",
            lr("ref", "ref.md"),
            {**f, "section": "functional specs", "func_id": "entry-point"},
        ),
    ]
    got = [(x.name, x.fields, x.about) for x in res.findings]
    key = lambda t: t[0] + repr(sorted(t[1].items())) + repr(sorted(t[2].items()))
    assert sorted(got, key=key) == sorted(exp, key=key), f"expected {exp}, got {got}"

    exp_tree = {
        SEC: [
            {"markdown": "- :Implementation: is built from this module alone."},
            {
                "markdown": "- See `[resource]notes` and `[resource]plans`.",
                "linked_resources": [lr("notes", "notes.md"), lr("plans", "plans.md")],
            },
            {
                "markdown": "- See `[resource]notes_v2`, `[resource]old]v2`, `[resource]mine`, `[resource]a & b` and `[resource]n`.",
                "linked_resources": [
                    lr("notes_v2", "notes-v2.md"),
                    lr("old]v2", "old.md"),
                    lr("mine", "my_notes.md"),
                    lr("a & b", "a.md"),
                    lr("n", "n.md"),
                ],
            },
            {"markdown": "- See `[resource]guide`."},
            {
                "markdown": "- See `[resource]draft`.",
                "linked_resources": [lr("draft", "draft.md")],
            },
        ],
        "functional specs": [
            {"id": "entry-point", "linked_resources": [lr("ref", "ref.md")]}
        ],
    }
    t = res.tree
    assert t is not None, "no tree"
    assert set(t) == set(exp_tree), f"sections {list(t)}"
    got_sec = [dict(i) for i in t[SEC]]
    assert len(got_sec) == 5, f"items {got_sec}"
    # the scenario shows only `markdown` for item 4: linked_resources is not compared there
    assert got_sec[3]["markdown"] == exp_tree[SEC][3]["markdown"], got_sec[3]
    for i in (0, 1, 2, 4):
        assert got_sec[i] == exp_tree[SEC][i], f"item {i + 1}: expected {exp_tree[SEC][i]}, got {got_sec[i]}"
    fs = t["functional specs"]
    assert len(fs) == 1
    assert fs[0]["id"] == "entry-point"
    assert fs[0]["linked_resources"] == [lr("ref", "ref.md")], fs[0]
