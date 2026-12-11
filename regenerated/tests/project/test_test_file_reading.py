"""Conformance tests of the functionality test-file-reading."""

TEST_FILE = (
    "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n# runs\nIt runs.\n\n***acceptance tests***\n"
)


def test_file_named_from_entry_directory(scenario):
    scenario.write("proj/main.plain", scenario.WELL_FORMED)
    scenario.write("proj/tests/main/entry-point.plain", TEST_FILE)
    scenario.write("proj/tests/main/notes.md", b"\xff\xfe")
    scenario.write(
        "real-elsewhere/t2.plain", TEST_FILE.replace("# runs\nIt runs.", "# runs-elsewhere\nIt runs from elsewhere.")
    )
    scenario.symlink("elsewhere", "real-elsewhere")
    result = scenario.project("proj/main.plain", dirs=["proj"], tests=["proj/tests", "elsewhere"])
    scenario.check_result(
        result,
        {
            "modules": [
                {
                    "name": "main",
                    "tree": {
                        "functional specs": [
                            {
                                "id": "entry-point",
                                "conformance_tests": [
                                    {"id": "runs", "text": "It runs."},
                                    {"id": "runs-elsewhere", "text": "It runs from elsewhere."},
                                ],
                            }
                        ]
                    },
                }
            ],
            "test files": [
                {"name": "tests/main/entry-point.plain", "module": "main", "func_id": "entry-point"},
                {"name": "../elsewhere/t2.plain", "module": "main", "func_id": "entry-point"},
            ],
            "resources": {},
            "findings": [],
        },
    )
