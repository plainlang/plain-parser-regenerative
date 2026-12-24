import pytest

from plain_parser import plain_file
from plain_parser.exceptions import PlainSyntaxError

REQS = "***implementation reqs***\n\n- Use Python.\n\n"
FUNCS = "***functional specs***\n\n# do-it\nIt works.\n"


def write(tmp_path, name, text):
    (tmp_path / name).write_text(text, encoding="utf-8")


def test_import_order_puts_used_modules_first(tmp_path):
    write(tmp_path, "a.plain", "---\nimports: [b, c]\n---\n***implementation reqs***\n\n- a\n")
    write(tmp_path, "b.plain", "---\nimports: c\n---\n***implementation reqs***\n\n- b\n")
    write(tmp_path, "c.plain", "***implementation reqs***\n\n- c\n")
    write(tmp_path, "app.plain", "---\nimports: [a]\n---\n" + FUNCS)
    _, tree, _ = plain_file.plain_file_parser("app.plain", [str(tmp_path)])
    assert [item["markdown"] for item in tree["implementation reqs"]] == ["- c", "- b", "- a"]


def test_module_that_imports_its_own_name(tmp_path):
    write(tmp_path, "app.plain", "---\nimports: [app]\n---\n" + REQS + FUNCS)
    with pytest.raises(PlainSyntaxError, match="cycle"):
        plain_file.plain_file_parser("app.plain", [str(tmp_path)])


def test_shared_definition_from_an_import_is_not_added_twice(tmp_path):
    write(tmp_path, "common.plain", "***definitions***\n\n- :Money: is an amount.\n\n" + REQS)
    head = '---\nimports: [common]\n{}\n---\n'
    write(tmp_path, "core.plain", head.format('exported_concepts: [":Money:"]') + FUNCS)
    write(tmp_path, "service.plain", head.format("base: [core]") + FUNCS.replace("It works.", "It counts :Money:."))
    chain = plain_file.parse_module_chain("service.plain", [str(tmp_path)])
    assert [name for name, _ in chain] == ["core", "service"]
    assert len(chain[1][1]["definitions"]) == 1


def test_exported_entry_must_be_a_concept(tmp_path):
    write(tmp_path, "app.plain", "---\nexported_concepts: [User]\n---\n" + REQS + FUNCS)
    with pytest.raises(PlainSyntaxError):
        plain_file.plain_file_parser("app.plain", [str(tmp_path)])


def test_trees_of_the_chain_do_not_share_entries(tmp_path):
    write(tmp_path, "core.plain", '---\nexported_concepts: [":User:"]\n---\n***definitions***\n\n- :User: is a person.\n\n' + REQS + FUNCS)
    write(tmp_path, "service.plain", "---\nbase: core\n---\n" + REQS + FUNCS)
    (_, core), (_, service) = plain_file.parse_module_chain("service.plain", [str(tmp_path)])
    assert core["definitions"] == service["definitions"]
    assert core["definitions"][0] is not service["definitions"][0]
