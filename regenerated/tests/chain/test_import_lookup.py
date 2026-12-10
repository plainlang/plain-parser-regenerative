"""Conformance tests of the functionality import-lookup."""

ENTRY = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
ALONE = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"


def test_import_subdirectory_name(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - lib/shared\n---\n" + ALONE + ENTRY,
            "lib/shared.plain": "***implementation reqs***\n\n- :Implementation: follows the shared rule.\n",
        }
    )
    result = scenario.project("main.plain")
    scenario.check_result(
        result,
        {
            "modules": [
                {
                    "name": "main",
                    "tree": {
                        "implementation reqs": [
                            {"markdown": "- :Implementation: follows the shared rule."},
                            {"markdown": "- :Implementation: is built from this module alone."},
                        ]
                    },
                }
            ],
            "findings": [],
        },
    )


def test_import_include_from_template_dir(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - library\n---\n" + ALONE + ENTRY,
            "library.plain": '***definitions***\n\n{% include "glossary.plain" %}\n\n'
            "***implementation reqs***\n\n- :Implementation: follows the library rule.\n",
            "templates/glossary.plain": "- <Task> is a unit of work.\n",
        }
    )
    result = scenario.project("main.plain")
    scenario.check_result(
        result,
        {
            "modules": [
                {
                    "name": "main",
                    "tree": {
                        "definitions": [{"markdown": "- <Task> is a unit of work."}],
                        "implementation reqs": [
                            {"markdown": "- :Implementation: follows the library rule."},
                            {"markdown": "- :Implementation: is built from this module alone."},
                        ],
                    },
                }
            ],
            "findings": [],
        },
    )


def test_import_include_not_found(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - lib/library\n---\n" + ALONE + ENTRY,
            "lib/library.plain": '***definitions***\n\n{% include "glossary.plain" %}\n\n'
            "***implementation reqs***\n\n- :Implementation: follows the library rule.\n",
        }
    )
    result = scenario.project("main.plain")
    scenario.check_findings(
        result,
        [scenario.finding("included-template-not-found", {"template": "glossary.plain"}, file="lib/library.plain")],
    )


def test_imported_not_utf8(scenario):
    scenario.write(
        "main.plain",
        "---\nimport:\n  - lib/shared\n---\n" + ALONE + ENTRY,
    )
    scenario.write(
        "lib/shared.plain",
        b"***implementation reqs***\n\n- :Implementation: follows the shared rule. It serves caf\xe9",
    )
    result = scenario.project("main.plain")
    scenario.check_findings(result, [scenario.finding("file-not-utf8", file="lib/shared.plain")])
