"""Conformance tests of the functionality test-file-discovery."""

HEAD = "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n"


def file_of(scenario_id, text):
    return HEAD + f"# {scenario_id}\n{text}\n\n***acceptance tests***\n"


def test_files_before_subdirectories(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED)
    scenario.write("tests/z.plain", file_of("in-z", "It runs from z."))
    scenario.write("kept/b.plain", file_of("in-b", "It runs from b."))
    scenario.write("tests/a/q.plain", file_of("in-a-q", "It runs from a/q."))
    scenario.symlink("tests/again", "tests")
    scenario.symlink("tests/b.plain", "kept/b.plain")
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_modules(
        result,
        [
            {
                "name": "main",
                "tree": {
                    "functional specs": [
                        {
                            "id": "entry-point",
                            "conformance_tests": [
                                {"id": "in-b", "text": "It runs from b."},
                                {"id": "in-z", "text": "It runs from z."},
                                {"id": "in-a-q", "text": "It runs from a/q."},
                            ],
                            "acceptance_tests": [],
                        }
                    ]
                },
            }
        ],
    )
    scenario.check_findings(result, [])


def test_files_merged_in_discovery_order(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED)
    scenario.write(
        "tests/a.plain",
        HEAD + "# first\nIt runs first.\n\n***acceptance tests***\n\n# first-fails\nIt fails first.\n",
    )
    scenario.write("tests/b.plain", file_of("second", "It runs second."))
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_modules(
        result,
        [
            {
                "name": "main",
                "tree": {
                    "functional specs": [
                        {
                            "id": "entry-point",
                            "conformance_tests": [
                                {"id": "first", "text": "It runs first."},
                                {"id": "second", "text": "It runs second."},
                            ],
                            "acceptance_tests": [{"id": "first-fails", "text": "It fails first."}],
                        }
                    ]
                },
            }
        ],
    )
    scenario.check_findings(result, [])


def test_every_faulty_file_reported(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED)
    scenario.write("tests/a.plain", file_of("runs", "It runs." + "A" * 9000))
    scenario.write(
        "tests/b.plain", file_of("runs", "It runs.").replace("module: main", "module: other").encode("utf-8").replace(b"It runs.", b"It runs.\xff")
    )
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_findings(
        result,
        [
            scenario.finding("base64-data-in-plain-file", {"length": 9000}, file="tests/a.plain"),
            scenario.finding("file-not-utf8", file="tests/b.plain"),
        ],
    )
