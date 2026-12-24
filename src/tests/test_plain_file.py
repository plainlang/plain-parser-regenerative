import pytest

from plain_parser import plain_file
from plain_parser.exceptions import MissingFunctionalitiesError, ModuleDoesNotExistError, PlainSyntaxError

MODULE = "***implementation reqs***\n\n- Use Python.\n  - Use pip.\n\n***functional specs***\n\n# say-hello\nThe app prints hello.\n"


def parse(tmp_path, text, name="app.plain"):
    (tmp_path / name).write_text(text, encoding="utf-8")
    return plain_file.plain_file_parser(name, [str(tmp_path)])


def test_module_names():
    assert plain_file.get_filename_from_module_name("billing/invoices") == "billing/invoices.plain"
    assert plain_file.get_module_name_from_filename("billing/invoices.plain") == "billing/invoices"


def test_minimal_module(tmp_path):
    name, tree, base = parse(tmp_path, MODULE)
    assert (name, base) == ("app", [])
    assert tree["implementation reqs"] == [{"markdown": "- Use Python.\n  - Use pip."}]
    assert tree["functional specs"][0]["id"] == "say-hello"
    assert tree["functional specs"][0]["markdown"] == "The app prints hello."


def test_missing_module(tmp_path):
    with pytest.raises(ModuleDoesNotExistError):
        plain_file.plain_file_parser("missing.plain", [str(tmp_path)])


def test_directory_with_the_module_name_is_not_a_module(tmp_path):
    (tmp_path / "app.plain").mkdir()
    with pytest.raises(ModuleDoesNotExistError):
        plain_file.plain_file_parser("app.plain", [str(tmp_path)])


def test_comment_lines_keep_the_line_numbers(tmp_path):
    text = "> c\n> c\n" + MODULE.replace("# say-hello", "# Say_Hello")
    with pytest.raises(PlainSyntaxError, match="line 10"):
        parse(tmp_path, text)


def test_fenced_lines_in_a_body_are_text(tmp_path):
    text = MODULE + "\n```\n# not a heading\n***not a section***\n```\n"
    _, tree, _ = parse(tmp_path, text)
    assert "# not a heading" in tree["functional specs"][0]["markdown"]


def test_no_functional_specs_section(tmp_path):
    with pytest.raises(MissingFunctionalitiesError):
        parse(tmp_path, "***implementation reqs***\n\n- Use Python.\n")


def test_unquoted_concept_entry_is_a_token(tmp_path):
    metadata, _ = plain_file.split_frontmatter("---\nexported_concepts:\n  - :User:\n---\n", "module 'app'")
    assert plain_file.read_frontmatter(metadata, "module 'app'").exported_concepts == [":User:"]


@pytest.mark.parametrize("line", ["imports:", 'base: [""]', "imports: {a: b}", "requires: [core]", "import: common"])
def test_invalid_frontmatter_values(tmp_path, line):
    with pytest.raises(PlainSyntaxError):
        parse(tmp_path, f"---\n{line}\n---\n{MODULE}")
