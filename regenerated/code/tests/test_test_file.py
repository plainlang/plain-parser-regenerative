from plain_parser import read_test_file

HEAD = "---\nmodule: m\nfunc_id: f\n---\n"
P = "tests/main/entry-point.plain"


def run(text, tail="\n***conformance tests***\n***acceptance tests***\n"):
    r = read_test_file(P, text + tail, [])
    return r, [(f.name, f.fields, f.about) for f in r.findings]


def test_valid_header_text_values_stripped():
    r, f = run("---\nmodule:   main \nfunc_id: 5\n---\n")
    assert f == [] and (r.module, r.func_id) == ("main", "5")


def test_not_yaml_and_duplicate_key():
    for t in ("---\na: [1\n---\n", "---\nmodule: a\nmodule: b\nfunc_id: c\n---\n"):
        r, f = run(t)
        assert [x[0] for x in f] == ["test-file-frontmatter-not-yaml"]
        assert f[0][2] == {"file": P} and r.module is None


def test_missing_keys_or_frontmatter():
    for t in ("", "---\nmodule: a\n---\n", "---\n- a\n---\n", "> no front\n"):
        _, f = run(t)
        assert [x[0] for x in f] == ["test-file-without-module-and-func-id"]


def test_empty_and_unknown_keys():
    r, f = run("---\nmodule: '  '\nfunc_id: [a]\nx: 1\ny: 2\n---\n")
    assert [(n, d) for n, d, _ in f] == [
        ("test-file-empty-frontmatter-key", {"key": "module"}),
        ("test-file-empty-frontmatter-key", {"key": "func_id"}),
        ("test-file-unknown-frontmatter-key", {"key": "x"}),
        ("test-file-unknown-frontmatter-key", {"key": "y"}),
    ]
    assert r.module is None and r.func_id is None


H = "---\nmodule: a\nfunc_id: b\n---\n"


def names(body):
    r, f = run(H + body, '')
    return r, [(n, d, a) for n, d, a in f]


def test_sections_ok_and_scenarios():
    r, f = names("***conformance tests***\n# one  \ntext\n# two\nmore\n***acceptance tests***  \n")
    assert f == []
    assert [s["id"] for s in r.conformance_tests] == ["one", "two"]
    assert r.conformance_tests[0]["text"] == "text"
    assert r.acceptance_tests == []


def test_missing_and_order():
    r, f = names("***acceptance tests***\n")
    assert [x[0] for x in f] == ["test-file-sections-out-of-order", "missing-test-file-section"] or [x[0] for x in f] == ["test-file-sections-out-of-order"]
    assert r.conformance_tests is None
    _, f = names("")
    assert [(n, d) for n, d, _ in f] == [
        ("missing-test-file-section", {"heading": "conformance tests"}),
        ("missing-test-file-section", {"heading": "acceptance tests"}),
    ]


def test_unknown_duplicate():
    _, f = names("***x***\n***conformance tests***\n***conformance tests***\n")
    assert [n for n, _, _ in f] == ["unknown-test-file-section", "duplicate-test-file-section"]
    assert f[1][2] == {"file": P, "section": "conformance tests"}


def test_open_fence_suppresses_missing():
    _, f = names("***conformance tests***\n# a\n```\nx\n")
    assert [n for n, _, _ in f] == ["scenario-code-block-not-closed"]


def test_scenario_headings():
    _, f = names("***conformance tests***\nfoo\n## h\n# Bad\n#\n# ok\nt\n# ok\nt\n***acceptance tests***\n")
    assert [(n, d) for n, d, _ in f] == [
        ("content-before-first-scenario", {"heading": "conformance tests", "raw": "foo"}),
        ("invalid-scenario-id", {"raw": "Bad"}),
        ("invalid-scenario-id", {"raw": ""}),
        ("duplicate-scenario-id", {"scenario_id": "ok"}),
        ("scenario-without-text", {"scenario_id": "Bad"}),
        ("scenario-without-text", {"scenario_id": ""}),
    ]
    assert f[3][2]["scenario_id"] == "ok"


def test_preamble():
    _, f = names("\n> c\n# first\ntext\nmore\n***conformance tests***\n***acceptance tests***\n")
    assert [(n, d) for n, d, _ in f] == [
        ("scenario-before-first-section", {"scenario_id": "first"}),
    ]


def test_liquid_writes_scenarios_and_raw():
    body = (
        "***conformance tests***\n{% assign n = 'a-b' %}\n# {{ n }}\n"
        "{% raw %}{{ x }}{% endraw %}\n***acceptance tests***\n"
    )
    r = read_test_file("t/x.plain", HEAD + body, [])
    assert r.findings == []
    assert r.conformance_tests[0]["id"] == "a-b"
    assert r.conformance_tests[0]["text"] == "{{ x }}"


def test_liquid_fault_no_body_check_and_frontmatter_reported():
    text = "---\nmodule: [\n---\n***bogus***\n{{ nope }}\n"
    r = read_test_file("t/x.plain", text, [])
    names = [f.name for f in r.findings]
    assert names == ["test-file-frontmatter-not-yaml", "undefined-liquid-variable"]
    assert r.findings[1].fields["template"] == "t/x.plain"
    assert r.conformance_tests is None


def test_liquid_line_of_structure_finding():
    r = read_test_file("t/x.plain", HEAD + "{% if false %}\nx\n{% endif %}\n***conformance tests***\n# A\n", [])
    f = [f for f in r.findings if f.name == "invalid-scenario-id"][0]
    assert f.line == 9


def test_scenario_text_markdown_and_comments():
    r, f = names("***conformance tests***\n# one\n> note\n\n* a\n* b\n***acceptance tests***\n")
    assert f == []
    assert r.conformance_tests[0]["text"] == "* a\n* b"


def test_scenario_without_text():
    r, f = names("***conformance tests***\n# one\n> c\n***acceptance tests***\n")
    assert ("scenario-without-text", {"scenario_id": "one"}) in [(n, d) for n, d, _ in f]
    assert r.conformance_tests is None


def test_scenario_fence_and_open_fence():
    r, f = names("***conformance tests***\n# one\n```\n# x\n***acceptance tests***\n> c\n```\n***acceptance tests***\n")
    assert f == []
    assert "# x" in r.conformance_tests[0]["text"]
    r, f = names("***conformance tests***\n# one\n```\nx\n")
    assert [(n, d) for n, d, _ in f] == [("scenario-code-block-not-closed", {"scenario_id": "one"})]


def test_comment_rule():
    ok = "***conformance tests***\n# one\nx\n> c\n- item\n> d\n# two\ny\n***acceptance tests***\n"
    assert names(ok)[1] == []
    r, f = names("***conformance tests***\n# one\n> c\n## Sub\ntext\n***acceptance tests***\n")
    assert [n for n, _, _ in f] == ["test-file-line-joined-to-comment"]
    r, f = names("***conformance tests***\n# one\nx\n> c\n***acceptance tests***\n")
    assert [n for n, _, _ in f] == ["test-file-line-joined-to-comment"]
    r, f = names("***conformance tests***\n# one\nx\n> c\n***\n***acceptance tests***\n")
    assert [n for n, _, _ in f] == ["unknown-test-file-section"]


def test_scenario_link_recording():
    src = (
        "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n# runs\n"
        "See [a *b*](x.md), [r][1], ![i](i.png) <http://h.io> `[c](c.md)`.\n"
        "> [k](k.md)\n\n[1]: y.md\n\n***acceptance tests***\n"
    )
    r = read_test_file("tests/main/entry-point.plain", src, [])
    assert r.findings == []
    sc = r.conformance_tests[0]
    assert sc["linked_resources"] == [
        {"text": "a b", "target": "x.md"},
        {"text": "r", "target": "y.md"},
    ]
    assert "`[resource]a b`" in sc["text"]
    assert "[k]" not in sc["text"]
