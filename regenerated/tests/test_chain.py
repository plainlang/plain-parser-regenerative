"""Unit tests of the chain of a project: imports, requires, exports and renderable modules."""

from conftest import shown


def rules(module):
    return [item["markdown"].split("follows the ")[-1].split(" rule")[0] for item in module["tree"]["implementation reqs"]]


def test_a_module_that_imports_itself_is_circular_and_not_merged_into_itself(project):
    result = project("main.plain", "chain/import-self")
    assert sorted(f.name for f in result.findings) == ["circular-import", "imported-module-with-functional-specs"]
    assert all(f.fields == {"module": "main"} and f.about == {"file": "main.plain"} for f in result.findings)
    assert len(result.modules[0]["tree"]["implementation reqs"]) == 1


def test_a_module_that_requires_itself_is_circular(project):
    result = project("main.plain", "chain/requires-self")
    assert [shown(f) for f in result.findings] == [("circular-requires", {"module": "main"}, {"file": "main.plain"})]
    assert result.modules is None


def test_deep_imports_come_deepest_first_and_once(project):
    result = project("main.plain", "chain/deep-imports")
    assert result.findings == []
    assert rules(result.modules[0])[:3] == ["c", "b", "a"]
    assert len(result.modules[0]["tree"]["implementation reqs"]) == 4


def test_an_import_brings_in_the_sections_the_importer_lacks_in_section_order(project):
    result = project("main.plain", "chain/import-sections")
    assert list(result.modules[0]["tree"]) == ["definitions", "implementation reqs", "test reqs", "functional specs"]


def test_a_required_module_that_is_not_utf8_leaves_no_modules(project):
    result = project("main.plain", "chain/required-not-utf8")
    assert [shown(f) for f in result.findings] == [("file-not-utf8", {}, {"file": "base.plain"})]
    assert result.modules is None


def test_a_required_module_without_a_tree_leaves_no_modules(project):
    result = project("main.plain", "chain/required-no-tree")
    assert [f.name for f in result.findings] == ["text-outside-functional-specs"]
    assert result.modules is None


def test_an_import_without_a_tree_is_not_merged_and_hides_missing_implementation_reqs(project):
    result = project("main.plain", "chain/import-no-tree")
    assert [(f.name, f.about["file"]) for f in result.findings] == [("text-outside-functional-specs", "bad.plain")]
    assert list(result.modules[0]["tree"]) == ["functional specs"]


def test_an_import_listed_twice_is_merged_once_without_a_finding(project):
    result = project("main.plain", "chain/duplicate-import-entries")
    assert result.findings == []
    assert rules(result.modules[0])[0] == "shared" and len(rules(result.modules[0])) == 2


def test_a_text_value_of_exported_concepts_is_one_entry(project):
    result = project("main.plain", "chain/text-export")
    assert result.findings == []


def test_the_requires_list_of_an_imported_module_is_not_followed(project):
    result = project("main.plain", "chain/imported-requires-not-followed")
    assert result.findings == []
    assert [module["name"] for module in result.modules] == ["main"]
