"""Unit tests of reading a test plain file: header, sections, scenarios, fences, comments and links."""

from conftest import shown

FILE = {"file": "tests/main/entry-point.plain"}


def test_crlf_lines_are_counted_once(read_test):
    result = read_test("test-file/crlf")
    assert [shown(f) for f in result.findings] == [
        ("unknown-test-file-section", {"raw": "***edge***"}, {**FILE, "section": "acceptance tests"})
    ]
    assert result.findings[0].line == 13
    assert result.conformance_tests is None and result.acceptance_tests is None


def test_a_link_never_gives_a_finding_and_an_image_is_not_recorded(read_test):
    result = read_test("test-file/bad-link-no-finding")
    assert result.findings == []
    assert result.conformance_tests[0]["linked_resources"] == [
        {"text": "x", "target": "https://a.b/c.plain"},
        {"text": "", "target": "./d.md"},
    ]
    assert result.conformance_tests[0]["text"] == "See `[resource]x`, `[resource]` and ![i](i.png)."


def test_a_longer_fence_holds_a_shorter_one_and_section_lines(read_test):
    result = read_test("test-file/tilde-fence")
    assert result.findings == []
    text = result.conformance_tests[0]["text"]
    assert text.startswith("It prints:\n~~~~\n```\n***acceptance tests***\n~~~\n# not a heading\n~~~~") and text.endswith("Done.")
    assert result.acceptance_tests == []


def test_indented_comment_lines_are_left_out(read_test):
    result = read_test("test-file/indented-comment")
    assert result.findings == []
    assert result.conformance_tests[0]["text"] == "It runs.\n\nIt exits."


def test_a_hash_without_a_space_is_a_text_line(read_test):
    result = read_test("test-file/hash-without-space")
    assert [shown(f) for f in result.findings] == [
        (
            "content-before-first-scenario",
            {"heading": "conformance tests", "raw": "#runs"},
            {**FILE, "section": "conformance tests"},
        )
    ]


def test_a_file_of_its_frontmatter_alone_lacks_both_sections_and_has_none(read_test):
    result = read_test("test-file/empty-body")
    assert sorted(f.fields["heading"] for f in result.findings) == ["acceptance tests", "conformance tests"]
    assert (result.module, result.func_id) == ("main", "entry-point")
    assert result.conformance_tests is None


def test_code_variables_of_each_scenario_are_in_the_order_rendered(read_test):
    result = read_test("test-file/two-scenarios-code-variables")
    first, second = result.conformance_tests
    assert first["code_variables"] == [{"name": "a", "value": "one"}]
    assert second["code_variables"] == [{"name": "b", "value": "two"}, {"name": "a", "value": "one"}]
    assert second["text"] == "Use {{ b }} and {{ a }}."


def test_a_section_line_with_spaces_after_it_met_twice_is_a_duplicate(read_test):
    result = read_test("test-file/duplicate-section-trailing")
    assert [shown(f) for f in result.findings] == [
        ("duplicate-test-file-section", {"heading": "acceptance tests"}, {**FILE, "section": "acceptance tests"})
    ]
    assert result.findings[0].line == 13


def test_an_empty_key_leaves_that_value_absent_and_the_scenarios_read(read_test):
    result = read_test("test-file/empty-func-id-only")
    assert (result.module, result.func_id) == ("main", None)
    assert [shown(f) for f in result.findings] == [("test-file-empty-frontmatter-key", {"key": "func_id"}, FILE)]
    assert result.conformance_tests == [] and result.acceptance_tests == []


def test_a_comment_inside_a_list_item_of_a_scenario_is_left_out(read_test):
    result = read_test("test-file/list-and-quote-scenario")
    assert result.findings == []
    assert result.conformance_tests[0]["text"] == "- one\n- two"
