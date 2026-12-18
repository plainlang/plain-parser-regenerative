"""Unit tests of finding and reading the entry module of a project."""

from conftest import shown


def test_a_folder_named_like_the_module_does_not_hide_the_file_in_a_later_directory(project):
    result = project("main.plain", "files/dir-not-file/first", "files/dir-not-file/second")
    assert result.findings == []
    assert [module["name"] for module in result.modules] == ["main"]


def test_a_dotted_module_name_keeps_its_dots(project):
    result = project("specs/a.b.plain", "files/dotted-name")
    assert result.findings == []
    assert result.modules[0]["name"] == "a.b"


def test_a_windows_path_names_the_module_by_its_file_name(project):
    result = project("specs\\a.b.plain", "files/dotted-name")
    assert result.findings == [] and result.modules[0]["name"] == "a.b"


def test_the_suffix_is_the_last_extension_of_the_file_name(project):
    result = project("specs/main.tar.gz", "files/dotted-name")
    assert [shown(f) for f in result.findings] == [
        ("file-extension-not-plain", {"suffix": ".gz"}, {"file": "main.tar.gz"})
    ]
    assert result.modules is None


def test_text_beyond_ascii_is_read(project):
    result = project("main.plain", "files/non-ascii")
    assert result.findings == []
    assert "café \U0001F600" in result.modules[0]["tree"]["functional specs"][0]["markdown"]


def test_an_entry_module_with_a_structure_fault_is_listed_by_its_name_alone(project):
    result = project("main.plain", "files/no-tree")
    assert [f.name for f in result.findings] == ["text-outside-functional-specs"]
    assert result.modules == [{"name": "main"}]
    assert result.test_files is None and result.resources is None


def test_a_project_gives_no_test_files_or_resources_without_test_folders(project):
    result = project("main.plain", "files/non-ascii")
    assert (result.test_files, result.resources) == (None, None)
