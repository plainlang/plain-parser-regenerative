from pathlib import Path

from plain_parser import read_module

DATA = Path(__file__).parent / "data"
WELL = (DATA / "well-formed.plain").read_text()


def read(text):
    return read_module("main.plain", text, [])


def names(result):
    return [f.name for f in result.findings]


def test_well_formed():
    r = read(WELL)
    assert r.findings == [] and r.name == "main" and r.frontmatter == {}


def test_line_endings():
    r = read("a\r\nb\rc\nd")
    assert r.text.split("\n") == ["a", "b", "c", "d"]


def test_base64_blob():
    blob = "A" * 8192
    r = read(WELL + blob + "\n")
    assert [(f.name, f.fields, f.about) for f in r.findings] == [
        ("base64-data-in-plain-file", {"length": 8192}, {"file": "main.plain"})
    ]
    r = read(WELL + "data:image/png;base64," + blob + "==\n" + blob + "\n")
    assert [f.fields["length"] for f in r.findings] == [8192 + 22 + 2, 8192]
    assert read(WELL + "A" * 8191).findings == []


def fm(body):
    return read("---\n" + body + "\n---\n" + WELL)


def test_scalars_are_text():
    r = fm("plain: 0.4\ndescription: yes\nn: !!int 5")
    assert r.frontmatter == {"plain": "0.4", "description": "yes", "n": "5"}
    assert r.findings == []


def test_delimiters():
    assert read("----\na: 1\n---\n" + WELL).frontmatter == {}
    assert read("\n\n---  \na: 1\n--- \t\n" + WELL).frontmatter == {"a": "1"}
    assert read("---\na: 1\n" + WELL).frontmatter == {}
    assert read("---\n---\n" + WELL).frontmatter == {}


def test_bad_yaml():
    r = fm("a: [1\nb: 2")
    assert names(r) == ["frontmatter-not-yaml"] and r.frontmatter is None
    assert "yaml_error" in r.findings[0].fields
    assert names(fm("a: 1\na: 2")) == ["frontmatter-not-yaml"]


def test_not_mapping():
    for body in ("- a", "just text"):
        r = fm(body)
        assert names(r) == ["frontmatter-not-mapping"] and r.frontmatter is None


def test_tree_empty_section():
    r = read("***implementation reqs***\n")
    assert r.tree == {"implementation reqs": []}


def test_tree_no_text_no_tree():
    assert read("{{ nope }}").tree is None


def test_tree_well_formed():
    r = read(WELL)
    assert r.tree == {
        "implementation reqs": [
            {"markdown": "- :Implementation: is built from this module alone."}
        ],
        "functional specs": [
            {
                "id": "entry-point",
                "markdown": ":Implementation: has an entry point.",
                "linked_resources": [],
                "conformance_tests": [],
                "acceptance_tests": [],
            }
        ],
    }


def test_item_text_nested_comment_and_code_variable():
    r = read(
        "{% assign v = 'q' %}***definitions***\n\n- :A: x\n  - nested {{ v | code_variable }}\n"
        "  > a comment\n"
    )
    (item,) = r.tree["definitions"]
    assert item["markdown"].startswith("- :A: x\n")
    assert "comment" not in item["markdown"]
    assert "nested {{ v }}" in item["markdown"]
    assert item["code_variables"] == [{"name": "v", "value": "q"}]
