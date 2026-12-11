"""Unit tests of the links of items and functionalities, the definitions and the concept lists."""

from conftest import shown

FILE = {"file": "main.plain"}
IMPL = {**FILE, "section": "implementation reqs", "item": 2}


def test_empty_and_trailing_slash_targets_are_not_clean_and_urls_are_not_relative(read):
    result = read("module-items/edge-targets")
    assert sorted(repr(shown(f)[:2]) for f in result.findings) == sorted(
        repr(each)
        for each in [
            ("link-target-path-not-simplified", {"target": "", "clean": "."}),
            ("link-target-path-not-simplified", {"target": "docs/", "clean": "docs"}),
            ("link-not-relative", {"text": "c", "target": "HTTP://x.y/z"}),
            ("link-not-relative", {"text": "d", "target": "C:/x"}),
        ]
    )
    assert all(f.about == IMPL for f in result.findings)
    assert result.tree is not None


def test_a_fragment_and_a_percent_escape_are_relative_targets(read):
    result = read("module-items/edge-targets")
    targets = [entry["target"] for entry in result.tree["implementation reqs"][1]["linked_resources"]]
    assert targets[-2:] == ["#anchor", "a%20b.md"]
    assert not [f for f in result.findings if f.fields.get("target") in ("#anchor", "a%20b.md")]


def test_links_in_a_body_skip_comments_and_code_and_keep_reading_order(read):
    result = read("module-items/links-in-body")
    entry = result.tree["functional specs"][0]
    assert entry["linked_resources"] == [
        {"text": "one", "target": "one.md"},
        {"text": "two", "target": "https://x.y/two.md"},
    ]
    assert "`[resource]one`" in entry["markdown"] and "[code](code.md)" in entry["markdown"]
    assert "hidden" not in entry["markdown"]


def test_a_link_fault_has_the_line_of_the_block_that_holds_the_link(read):
    result = read("module-items/links-in-body")
    assert [(f.name, f.line) for f in result.findings] == [("link-not-relative", 12)]
    assert result.findings[0].about == {**FILE, "section": "functional specs", "func_id": "entry-point"}


def test_definition_names_and_the_first_definition_only(read):
    result = read("module-items/definition-forms")
    assert [shown(f) for f in result.findings] == [
        (
            "definition-not-starting-with-concept",
            {"markdown": "- Two names :a b: and :c:."},
            {**FILE, "section": "definitions", "item": 2},
        )
    ]
    assert result.findings[0].line == 5


def test_links_of_a_definition_item_are_checked_too(read):
    result = read("module-items/link-in-definition")
    assert [shown(f) for f in result.findings] == [
        ("link-not-relative", {"text": "t", "target": "/abs/t.md"}, {**FILE, "section": "definitions", "item": 1})
    ]


def test_a_text_value_is_one_entry_and_a_mapping_with_a_list_value_fails(read):
    result = read("module-items/concept-list-shapes")
    assert all(f.name == "concept-list-item-not-one-concept" for f in result.findings)
    assert sorted(f.fields["directive"] for f in result.findings) == ["required_concepts", "required_concepts"]
    assert {f.fields["entry"] for f in result.findings} >= {"- :Board::"}
    assert all(f.about == FILE and f.line is None for f in result.findings)
    assert result.tree is not None
