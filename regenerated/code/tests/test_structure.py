from pathlib import Path

from plain_parser import read_module

WELL = (Path(__file__).parent / "data" / "well-formed.plain").read_text()


def read(text):
    return read_module("main.plain", text, [])


def summary(r):
    return [(f.name, f.fields, f.about) for f in r.findings]


def test_empty_sections_listed():
    r = read("***definitions***\n\n***test reqs***\n")
    assert r.tree == {"definitions": [], "test reqs": []} and r.findings == []


def test_unknown_section_names_open_section():
    r = read("***test reqs***\n\n***nope***\n")
    assert summary(r) == [
        ("unknown-section", {"heading": "nope"}, {"file": "main.plain", "section": "test reqs"})
    ]
    assert r.findings[0].line == 3 and r.tree is None


def test_unknown_first_section_and_escape():
    r = read("***implementation\\*reqs***\n")
    assert summary(r) == [
        ("unknown-section", {"heading": "implementation*reqs"}, {"file": "main.plain"})
    ]


def test_code_span_is_no_marker():
    r = read("***definitions***\n\n***`definitions`***\n")
    assert [f.name for f in r.findings] == ["text-outside-functional-specs"]
    assert r.findings[0].about["section"] == "definitions"


def test_inline_html_in_marker_is_text():
    r = read("***a<b>c***\n")
    assert summary(r)[0][:2] == ("unknown-section", {"heading": "a<b>c"})


def test_list_before_section():
    r = read("- a\n  - c\n- b\n")
    assert summary(r) == [("list-before-first-section", {"raw": "ac"}, {"file": "main.plain"})]


def test_empty_and_comment_items():
    r = read("***definitions***\n\n- a\n-\n- > note\n")
    assert [(f.name, f.about.get("item")) for f in r.findings] == [
        ("list-item-empty-or-starts-with-comment", 2),
        ("list-item-empty-or-starts-with-comment", 3),
    ]


def test_text_and_blocks_outside_functional_specs():
    r = read("***definitions***\n\nhello *x*\n\n```\ncode\n```\n\n---\n\n# h\n\n> q\n\n[r]: x.md\n")
    assert summary(r) == [
        ("text-outside-functional-specs", {"raw": "hello x"}, {"file": "main.plain", "section": "definitions"}),
        ("block-outside-functional-specs", {"raw": "code"}, {"file": "main.plain", "section": "definitions"}),
        ("block-outside-functional-specs", {"raw": ""}, {"file": "main.plain", "section": "definitions"}),
        ("heading-outside-functional-specs", {"raw": "h"}, {"file": "main.plain", "section": "definitions"}),
    ]


def test_after_unknown_marker_nothing_fails_but_items():
    r = read("***nope***\n\ntext\n\n- a\n-\n")
    assert [f.name for f in r.findings] == [
        "unknown-section",
        "list-item-empty-or-starts-with-comment",
    ]
    assert "section" not in r.findings[1].about


def test_items_in_order_and_well_formed():
    r = read(WELL)
    assert r.findings == [] and len(r.tree["implementation reqs"]) == 1


def _fm(front):
    from plain_parser import read_module

    text = open("tests/data/well-formed.plain").read()
    return read_module("m.plain", "---\n" + front + "\n---\n" + text, [])


def _names(front):
    return [(f.name, f.fields) for f in _fm(front).findings]


def test_directive_shapes():
    assert _names("import: a\nrequires: [b, c]\nexported_concepts: ''") == []
    assert _names("required_concepts:\n  - ':A:'\n  - \"':B:'\"") == [
        ("concept-list-item-not-one-concept", {"directive": "required_concepts", "entry": "- ':B:'"})
    ]
    assert _names("import: [a, '']") == [
        ("import-or-requires-item-not-module-name", {"directive": "import"})
    ]
    assert _names("requires:\n  - [a]\n  - b\n  - c: d") == [
        ("import-or-requires-item-not-module-name", {"directive": "requires"})
    ]
    assert _names("exported_concepts: {a: b}") == [
        ("frontmatter-value-not-list", {"directive": "exported_concepts"})
    ]
    assert _names("required_concepts: [[a], [b]]") == [
        ("concept-list-item-not-text-or-mapping", {"directive": "required_concepts"})
    ]
    r = _fm("import: {a: b}")
    assert r.tree is not None and r.text


def _mod(body):
    from plain_parser import read_module

    return read_module("m.plain", body, [])


def _nf(body):
    return [(f.name, f.fields) for f in _mod(body).findings]


def test_section_order():
    base = "***definitions***\n\n- :A: is x.\n\n"
    assert _nf(base + "***test reqs***\n\n- a\n\n***implementation reqs***\n\n- b\n") == []
    assert _nf("***test reqs***\n\n***definitions***\n") == [
        ("definitions-section-not-first", {})
    ]
    assert _nf("***test reqs***\n\n- a\n\n***test reqs***\n") == [
        ("duplicate-section", {"heading": "test reqs"})
    ]
    assert _nf(base + "***definitions***\n") == [
        ("duplicate-section", {"heading": "definitions"})
    ]
    r = _mod("***test reqs***\n\n- a\n\n***definitions***\n\n***test reqs***\n\n- b\n")
    assert [f.name for f in r.findings] == ["definitions-section-not-first", "duplicate-section"]


def test_functionalities():
    fs = "***functional specs***\n\n"
    ok = _mod(fs + "# a-1\nx\n\n# b\ny\n")
    assert [f["id"] for f in ok.tree["functional specs"]] == ["a-1", "b"]
    assert _nf("# t\n") == [("heading-outside-functional-specs", {"raw": "t"})]
    assert _nf("***nope***\n\n# t\n") == [("unknown-section", {"heading": "nope"})]
    assert _nf(fs + "# a\nx\n\n## b\n") == [("heading-not-level-one", {"level": 2, "raw": "b"})]
    assert _nf(fs + "# a\nx\n\n# Bad_Id\n") == [("invalid-func-id", {"raw": "Bad_Id"})]
    r = _mod(fs + "# a\nx\n\n# a\ny\n")
    assert [(f.name, f.fields) for f in r.findings] == [("duplicate-func-id", {"func_id": "a"})]
    assert r.findings[0].about["func_id"] == "a"
    assert _nf(fs + "# a\n\n# b\nx\n") == [("functionality-without-body", {"func_id": "a"})]
    assert _nf(fs + "# a\n> c\n") == [("functionality-without-body", {"func_id": "a"})]
    assert _nf(fs + "# a\nx\n\nTitle\n---\n") == [("underlined-heading", {"raw": "Title"})]
    assert _nf("***implementation reqs***\n\n- a\n\n  Title\n  ---\n") == [
        ("underlined-heading", {"raw": "Title"})
    ]
    assert _nf(fs + "# a\nx\n\n<div>\n# h\n</div>\n") == [("line-inside-html-block", {})]
    assert _nf(fs + "# a\nx\n\n<div>\n# h\n***test reqs***\n</div>\n") == [
        ("line-inside-html-block", {})
    ]
    assert _nf(fs + "# a\nx\n\n```\n# h\n```\n") == []


def test_old_syntax_rejection():
    r = read("***functional specs***\n\nloose\n\n> note\n\n- item\n\n# a-b\nbody\n")
    assert summary(r) == [
        ("content-before-first-functionality", {"raw": "loose"}, {"file": "main.plain", "section": "functional specs"}),
        ("content-before-first-functionality", {"raw": "item"}, {"file": "main.plain", "section": "functional specs"}),
    ]
    assert [f.line for f in r.findings] == [3, 7]
    r = read("***functional specs***\n\n***test reqs***\n")
    assert summary(r) == [
        ("functional-specs-without-functionality", {}, {"file": "main.plain", "section": "functional specs"})
    ]
    r = read("***functional specs***\n")
    assert [f.name for f in r.findings] == ["functional-specs-without-functionality"]


def test_test_section_guard():
    r = read("***implementation reqs***\n\n  ***conformance tests*** \t\n\n```\n***acceptance tests***\n```\n\nx ***acceptance tests***\n\nloose\n")
    assert summary(r) == [
        ("test-section-in-module", {"heading": "conformance tests"}, {"file": "main.plain"}),
        ("test-section-in-module", {"heading": "acceptance tests"}, {"file": "main.plain"}),
    ]
    assert [f.line for f in r.findings] == [3, 6] and r.tree is None


def test_comments_lazy_lines():
    base = "***implementation reqs***\n\n- :Implementation: x.\n\n***functional specs***\n\n# entry-point\nBody.\n"
    assert _nf(base) == []
    ok = base.replace("Body.\n", "Body.\n\n> note\n\nMore.\n")
    assert _nf(ok) == []
    bad = base.replace("Body.\n", "Body.\n\n> note\nlazy\n\nMore.\n")
    r = _mod(bad)
    assert [(f.name, f.line, f.about.get("func_id")) for f in r.findings] == [
        ("line-joined-to-comment", 11, "entry-point")
    ]
    item = base.replace("- :Implementation: x.\n", "- :Implementation: x.\n  > note\n  lazy\n")
    r = _mod(item)
    assert [(f.name, f.line, f.about.get("item")) for f in r.findings] == [
        ("line-joined-to-comment", 5, 1)
    ]
    sec = base.replace("***functional specs***", "> c\n***functional specs***")
    assert _mod(sec).findings[0].name == "line-joined-to-comment"
    code = base.replace("Body.\n", "Body.\n\n```\n> x\ny\n```\n")
    assert _nf(code) == []


def test_linked_resources():
    from plain_parser import read_module

    src = open("tests/data/well-formed.plain").read()
    src = src.replace(
        "- :Implementation: is built from this module alone.",
        "- :Implementation: uses [a *b*](x.md) and ![i](i.png) `[c](c.md)`.\n  - nested [n][r]\n\n[r]: n.md",
    ).replace(
        ":Implementation: has an entry point.",
        ":Implementation: has [e](e.md) <https://a.b>.",
    )
    tree = read_module("m.plain", src, []).tree
    item = tree["implementation reqs"][0]
    assert "`[resource]a b`" in item["markdown"] and "`[resource]n`" in item["markdown"]
    assert item["linked_resources"] == [
        {"text": "a b", "target": "x.md"},
        {"text": "n", "target": "n.md"},
    ]
    f = tree["functional specs"][0]
    assert f["linked_resources"] == [{"text": "e", "target": "e.md"}]
    assert "`[resource]e`" in f["markdown"]


def _link_module(item, body="x"):
    return WELL.replace(
        "- :Implementation: is built from this module alone.", item
    ).replace(":Implementation: has an entry point.", body)


def test_link_checks():
    r = read(_link_module("- a\n  - see [t](https://a.b/x.md) and [u](/abs.md)\n- [`c`](ok.md)"))
    assert r.tree is not None
    got = [(f.name, f.fields, f.about, f.line) for f in r.findings]
    base = {"file": "main.plain", "section": "implementation reqs"}
    assert got == [
        ("link-not-relative", {"text": "t", "target": "https://a.b/x.md"}, {**base, "item": 1}, 4),
        ("link-not-relative", {"text": "u", "target": "/abs.md"}, {**base, "item": 1}, 4),
        ("link-text-empty-or-not-plain", {"target": "ok.md"}, {**base, "item": 2}, 5),
    ]


def test_link_text_and_plain_target():
    r = read(
        _link_module(
            "- [a](d/n.md) [b\\`c](n.md) [](n.md) [**s**](n.md) [h &amp; <i>j</i>](n.md) [p](n.plain) [q](/x.plain)",
            "[f](g.plain)",
        )
    )
    names = [(f.name, f.fields.get("target")) for f in r.findings]
    assert [n for n, _ in names] == [
        "link-text-empty-or-not-plain",
        "link-text-empty-or-not-plain",
        "link-text-empty-or-not-plain",
        "link-to-plain-file",
        "link-not-relative",
        "link-to-plain-file",
    ]
    assert r.findings[-1].about["func_id"] == "entry-point"


def test_link_findings_absent_without_tree():
    r = read(_link_module("- [a](/x.md)\n\n# bad"))
    assert r.tree is None
    assert not [f for f in r.findings if f.name.startswith("link-")]


def test_link_clean_form_and_reference_style():
    r = read(
        _link_module(
            "- [a](./n.md) [b](d//n.md) [c](d/%s/n.md) [e](d/%s) [f](.) [g](/x//y.md)"
            " [h][r] [i][]\n\n[r]: n.md\n[i]: m.md" % ("." * 2, "." * 2)
        )
    )
    got = [(f.name, f.fields) for f in r.findings]
    assert got == [
        ("link-target-path-not-simplified", {"target": "./n.md", "clean": "n.md"}),
        ("link-target-path-not-simplified", {"target": "d//n.md", "clean": "d/n.md"}),
        ("link-target-path-not-simplified", {"target": "d/../n.md", "clean": "n.md"}),
        ("link-target-path-not-simplified", {"target": "d/..", "clean": "."}),
        ("link-not-relative", {"text": "g", "target": "/x//y.md"}),
        ("link-in-unsupported-form", {"text": "h", "target": "n.md"}),
        ("link-in-unsupported-form", {"text": "i", "target": "m.md"}),
    ]


def test_reference_link_with_unplain_text_not_form_checked():
    r = read(_link_module("- [**s**][r]\n\n[r]: n.md"))
    assert [f.name for f in r.findings] == ["link-text-empty-or-not-plain"]


def _defs(*items):
    return "***definitions***\n\n" + "\n".join(items) + "\n\n" + WELL


def test_definition_pattern():
    r = read(_defs("- :A: is x.", "- no concept", "- text\n  - :B: nested"))
    assert [(f.name, f.about, f.line) for f in r.findings] == [
        ("definition-not-starting-with-concept", {"file": "main.plain", "section": "definitions", "item": 2}, 4)
    ]
    assert r.findings[0].fields == {"markdown": "- no concept"}
    assert r.tree is not None


def test_definition_names():
    r = read(_defs("- :A:, :b c:,\n  :D-1: x", "- :A.b: ok"))
    assert [(f.name, f.fields, f.about["item"]) for f in r.findings] == [
        ("invalid-concept-name", {"candidate": ":b c:"}, 1)
    ]
    assert r.tree is not None


def test_concept_list_entries():
    def n(front):
        return [(f.name, f.fields) for f in _fm(front).findings]

    bad = "concept-list-item-not-one-concept"
    assert n("exported_concepts: ':A:'") == []
    assert n("exported_concepts: [':A:', ':b.c-1:']") == []
    assert n("exported_concepts:\n  - :A:") == []
    assert n("exported_concepts:\n  - :A: b") == [
        (bad, {"directive": "exported_concepts", "entry": "- :A: b"})
    ]
    assert n("required_concepts:\n  - x: y\n    z:") == [
        (bad, {"directive": "required_concepts", "entry": "- x: y"})
    ]
    assert n("required_concepts: [':A: x', '', ':A:']") == [
        (bad, {"directive": "required_concepts", "entry": "- :A: x"}),
        (bad, {"directive": "required_concepts", "entry": "- "}),
    ]
    assert n("required_concepts: [{}]") == [
        (bad, {"directive": "required_concepts", "entry": ""})
    ]
    assert n("import: [':A: x']") == []
