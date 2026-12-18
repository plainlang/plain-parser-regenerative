"""Unit tests of reading a project: test plain files, scenarios, linked files and the resource map."""

from conftest import shown


def names(result):
    return [file["name"] for file in result.test_files]


def scenarios(result, section="conformance_tests"):
    return [scenario["id"] for scenario in result.modules[-1]["tree"]["functional specs"][0][section]]


def test_files_are_read_folder_by_folder_files_first_by_code_point(project_in):
    result = project_in("project/order", tests=["tests", "extra", "missing"])
    assert result.findings == []
    assert names(result) == [
        "tests/B.plain",
        "tests/a.plain",
        "tests/Zed/deep.plain",
        "tests/sub/inner.plain",
        "extra/x.plain",
    ]
    assert scenarios(result) == ["upper", "lower", "deep", "inner", "extra"]


def test_a_directory_named_like_a_test_file_and_other_suffixes_are_not_read(project_in):
    result = project_in("project/order", tests=["tests"])
    assert "tests/folder.plain" not in names(result) and not any(name.endswith(".txt") for name in names(result))


def test_a_scenario_id_is_one_scenario_across_files_and_sections(project_in):
    result = project_in("project/dup-in-requires", tests=["tests"])
    assert [shown(f) for f in result.findings] == [
        (
            "duplicate-scenario-id-across-files",
            {"module": "main", "func_id": "entry-point", "first_file": "tests/one.plain"},
            {"file": "tests/two.plain", "section": "acceptance tests", "scenario_id": "runs"},
        )
    ]
    assert result.findings[0].line == 13
    assert scenarios(result) == ["runs", "other"] and scenarios(result, "acceptance_tests") == ["fails"]


def test_the_code_variables_of_a_scenario_are_kept_in_the_tree(project_in):
    result = project_in("project/code-variables", tests=["tests"])
    assert result.findings == []
    scenario = result.modules[0]["tree"]["functional specs"][0]["conformance_tests"][0]
    assert scenario["text"] == "Run {{ f }}." and scenario["code_variables"] == [{"name": "f", "value": "app.py"}]


def test_a_reference_style_link_of_a_scenario_fails_and_is_still_mapped(project_in):
    result = project_in("project/reference-link", tests=["tests"])
    assert [shown(f) for f in result.findings] == [
        (
            "link-in-unsupported-form",
            {"text": "the notes", "target": "notes.md", "file": "tests/t.plain", "scenario_id": "runs"},
            {"file": "tests/t.plain", "section": "conformance tests", "scenario_id": "runs"},
        )
    ]
    assert result.findings[0].line == 9
    assert result.resources == {"notes.md": {"path": "notes.md"}}


def test_a_file_with_a_structure_fault_still_has_its_functionality_covered(project_in):
    result = project_in("project/bound-with-fault", tests=["tests"], require=True)
    assert [f.name for f in result.findings] == ["missing-test-file-section"]
    assert names(result) == ["tests/t.plain"]


def test_an_empty_linked_file_loads_as_empty_text(project_in):
    result = project_in("project/load-empty", load=True)
    assert result.findings == []
    assert result.resources == {"empty.md": {"path": "empty.md", "text": ""}}
    assert result.test_files is None


def test_a_path_that_leaves_the_entry_directory_keeps_its_parent_segment(project_in):
    result = project_in("project/dotdot", path="app/main.plain", dirs=["app", "."])
    assert result.resources == {"../up.md": {"path": "../up.md"}}
