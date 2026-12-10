"""Unit tests of the structure of a module: sections, items, functionalities and comments."""

from conftest import shown

FILE = {"file": "main.plain"}


def test_list_markers_are_kept_in_item_text(read):
    result = read("module-structure/bullet-markers")
    assert result.findings == []
    assert result.tree["implementation reqs"] == [{"markdown": "* :Implementation: is built from this module alone."}]
    assert result.tree["test reqs"] == [{"markdown": "1. :Implementation: is tested."}, {"markdown": "2) :Implementation: is fast."}]


def test_items_count_on_across_the_lists_of_a_section(read):
    result = read("module-structure/items-across-lists")
    assert [item["markdown"][:2] for item in result.tree["implementation reqs"]] == ["- ", "* ", "1."]


def test_closing_hashes_are_not_part_of_the_func_id(read):
    result = read("module-structure/closing-hashes")
    assert result.findings == []
    assert result.tree["functional specs"][0]["id"] == "entry-point"


def test_table_outside_functional_specs_fails_with_its_text(read):
    result = read("module-structure/table-in-section")
    assert [shown(f) for f in result.findings] == [
        ("block-outside-functional-specs", {"raw": "abcd"}, {**FILE, "section": "implementation reqs"})
    ]
    assert result.tree is None


def test_link_definition_is_kept_in_a_body(read):
    result = read("module-structure/link-definition-kept")
    assert result.findings == []
    assert result.tree["functional specs"][0]["markdown"] == ":Implementation: has an entry point.\n\n[notes]: notes.md"


def test_html_inside_a_list_item_is_not_checked_for_headings(read):
    result = read("module-structure/html-in-item")
    assert result.findings == []
    assert "# not a heading" in result.tree["implementation reqs"][0]["markdown"]


def test_list_items_inside_a_comment_are_not_checked(read):
    result = read("module-structure/quote-with-list")
    assert result.findings == []
    assert result.tree["functional specs"][0]["markdown"] == ":Implementation: has an entry point."


def test_functionalities_keep_their_order_and_comments_are_left_out(read):
    result = read("module-structure/many-functionalities")
    assert result.findings == []
    bodies = {entry["id"]: entry["markdown"] for entry in result.tree["functional specs"]}
    assert list(bodies) == ["first-step", "second-step", "third-step"]
    assert "comment" not in bodies["first-step"] and bodies["first-step"].startswith("One.")
    assert bodies["second-step"] == "- Item.\n\n  More."
    assert bodies["third-step"] == "```\ncode\n```"


def test_after_an_unknown_marker_only_items_and_the_marker_fail(read):
    result = read("module-structure/unknown-then-valid")
    assert [shown(f) for f in result.findings] == [("unknown-section", {"heading": "unknown"}, FILE)]
    assert result.tree is None


def test_heading_text_reads_a_code_variable_as_its_value(read):
    result = read("module-structure/heading-code-variable")
    assert [shown(f) for f in result.findings] == [
        ("invalid-func-id", {"raw": "Bad_Id"}, {**FILE, "section": "functional specs"})
    ]
    assert result.findings[0].line == 8


def test_a_module_without_functional_specs_has_none(read):
    result = read("module-structure/no-functional-specs")
    assert result.findings == []
    assert list(result.tree) == ["implementation reqs"]


def test_a_module_without_blocks_has_an_empty_tree(read):
    result = read("module-structure/only-blank-lines")
    assert result.findings == [] and result.tree == {}
