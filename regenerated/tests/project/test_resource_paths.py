"""Conformance tests of the functionality resource-paths."""


def main(target):
    return (
        "***implementation reqs***\n\n"
        f"- :Implementation: is built from this module alone, see [notes]({target}).\n\n"
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
    )


def test_file_in_sibling_template_dir(scenario):
    scenario.write_all({"project/main.plain": main("notes.md"), "real-shared/notes.md": "Notes.\n"})
    scenario.symlink("shared", "real-shared")
    result = scenario.project("project/main.plain", dirs=["project", "shared"], tests=["project/tests"])
    scenario.check_result(
        result,
        {
            "modules": [{"name": "main"}],
            "test files": [],
            "resources": {"notes.md": {"path": "../shared/notes.md"}},
            "findings": [],
        },
    )


def test_parent_segment_cancelled(scenario):
    scenario.write_all(
        {"main.plain": main("../shared/notes.md"), "shared/notes.md": "Notes.\n", "templates/readme.md": "Templates.\n"}
    )
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_result(
        result,
        {
            "modules": [{"name": "main"}],
            "test files": [],
            "resources": {"../shared/notes.md": {"path": "shared/notes.md"}},
            "findings": [],
        },
    )


def test_first_directory_wins(scenario):
    scenario.write_all(
        {"main.plain": main("notes.md"), "notes.md": "Notes.\n", "templates/notes.md": "Template notes.\n"}
    )
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_result(
        result,
        {
            "modules": [{"name": "main"}],
            "test files": [],
            "resources": {"notes.md": {"path": "notes.md"}},
            "findings": [],
        },
    )
