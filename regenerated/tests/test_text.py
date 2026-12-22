"""Unit tests of reading the text of a module: line ends, frontmatter, Liquid, includes and code variables."""

import re

from conftest import shown

MAIN = {"file": "main.plain"}


def test_crlf_lines_are_counted_once(read):
    result = read("text/crlf-undefined")
    assert [shown(f) for f in result.findings] == [("undefined-liquid-variable", {"template": "main"}, MAIN)]
    assert result.findings[0].line == 9


def test_liquid_engine_error_is_a_render_error(read):
    result = read("text/render-error")
    assert [shown(f) for f in result.findings] == [("liquid-render-error", {"template": "main"}, MAIN)]
    assert result.findings[0].line == 9
    assert result.text is None


def test_whitespace_control_trims_around_tags(read):
    result = read("text/whitespace-control")
    assert result.findings == []
    assert result.text.endswith("ABC\n")


def test_line_after_a_comment_is_right(read):
    result = read("text/line-after-comment")
    assert [shown(f) for f in result.findings] == [("undefined-liquid-variable", {"template": "main"}, MAIN)]
    assert result.findings[0].line == 9


def test_error_in_nested_template_has_line_of_outer_include(read, tmp_path):
    result = read("text/nested-include-error")
    assert len(result.findings) == 1
    finding = result.findings[0]
    assert finding.name == "undefined-liquid-variable"
    assert finding.fields["template"].endswith("inner.plain")
    assert finding.about == MAIN
    assert finding.line == 10


def test_syntax_error_has_line_and_column(read):
    result = read("text/syntax-error-position")
    assert len(result.findings) == 1
    finding = result.findings[0]
    assert (finding.name, finding.fields["template"], finding.about) == ("invalid-liquid", "main", MAIN)
    assert "line" in finding.fields and "column" in finding.fields
    assert finding.line == 10
    assert result.text is None


def test_placeholders_are_unique_letters_and_digits(read):
    result = read("text/placeholders")
    placeholders = [entry["placeholder"] for entry in result.code_variables]
    assert [entry["name"] for entry in result.code_variables] == ["a", "b", "a"]
    assert len(set(placeholders)) == 3
    for placeholder in placeholders:
        assert re.fullmatch(r"[A-Za-z0-9]+", placeholder)
        assert result.text.count(placeholder) == 1
        assert not any(other != placeholder and placeholder in other for other in placeholders)


def test_include_with_a_variable_names_it_after_the_template(read):
    result = read("text/include-with")
    assert result.findings == []
    assert result.text.endswith("Item Board\n")
    assert list(result.included_templates) == ["item.plain"]


def test_template_outside_the_template_directories_is_not_found(read):
    result = read("text/include-path-out")
    assert [shown(f) for f in result.findings] == [
        ("included-template-not-found", {"template": "../outside.plain"}, MAIN)
    ]


def test_frontmatter_nested_values_are_text(read):
    result = read("text/frontmatter-nested")
    assert result.findings == []
    assert result.frontmatter == {
        "description": "A module.",
        "import": ["a", "b/c"],
        "meta": {"key": "value"},
        "flag": "true",
    }
    assert result.text.startswith("\n" * 9 + "***implementation reqs***")


def test_unclosed_frontmatter_is_no_frontmatter(read):
    result = read("text/frontmatter-unclosed")
    assert result.frontmatter == {}
    assert result.text.startswith("---\ndescription: A module.\n")


def test_raw_text_is_not_checked_and_keeps_its_lines(read):
    result = read("text/raw-block")
    assert [shown(f) for f in result.findings] == [("undefined-liquid-variable", {"template": "main"}, MAIN)]
    assert result.findings[0].line == 12


def test_each_base64_blob_is_one_finding(read):
    result = read("text/two-blobs")
    assert sorted(f.fields["length"] for f in result.findings if f.name == "base64-data-in-plain-file") == [8200, 9000]
