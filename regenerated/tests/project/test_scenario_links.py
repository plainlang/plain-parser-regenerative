"""Conformance tests of the functionality scenario-links."""

HEAD = "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n"
ALONE = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"


def test_scenario_link_in_resource_map(scenario):
    scenario.write_all(
        {
            "main.plain": scenario.WELL_FORMED,
            "notes.md": "Notes.\n",
            "tests/main/entry-point.plain": HEAD + "# runs\nIt reads [the notes](notes.md).\n\n***acceptance tests***\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"])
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
                                    {
                                        "id": "runs",
                                        "text": "It reads `[resource]the notes`.",
                                        "linked_resources": [{"text": "the notes", "target": "notes.md"}],
                                    }
                                ],
                            }
                        ]
                    },
                }
            ],
            "test files": [{"name": "tests/main/entry-point.plain", "module": "main", "func_id": "entry-point"}],
            "resources": {"notes.md": {"path": "notes.md"}},
            "findings": [],
        },
    )


def test_one_file_from_three_places(scenario):
    scenario.write_all(
        {
            "main.plain": "***definitions***\n\n- <Task> is described in [the notes](notes.md).\n\n"
            + ALONE
            + "***functional specs***\n\n# entry-point\n:Implementation: has an entry point that runs each <Task>, see [the notes](notes.md).\n",
            "notes.md": "Notes.\n",
            "tests/main/entry-point.plain": HEAD + "# runs\nIt reads [the notes](notes.md).\n\n***acceptance tests***\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_result(
        result,
        {
            "modules": [{"name": "main"}],
            "test files": [{"name": "tests/main/entry-point.plain", "module": "main", "func_id": "entry-point"}],
            "resources": {"notes.md": {"path": "notes.md"}},
            "findings": [],
        },
    )
    assert list(result.resources) == ["notes.md"]


def test_missing_scenario_link(scenario):
    scenario.write_all(
        {
            "main.plain": scenario.WELL_FORMED,
            "tests/main/notes.md": "Notes.\n",
            "notes2.md": "Notes.\n",
            "tests/main/entry-point.plain": HEAD
            + "# runs\nIt reads [the notes](notes.md).\n\n# odd\nIt reads [a`b](notes2.md).\n\n***acceptance tests***\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"])
    file = "tests/main/entry-point.plain"
    scenario.check_findings(
        result,
        [
            scenario.finding(
                "link-target-not-found",
                {"target": "notes.md", "directories": scenario.dirs_given, "file": file, "scenario_id": "runs"},
                file=file,
                section="conformance tests",
                scenario_id="runs",
            ),
            scenario.finding(
                "link-text-empty-or-not-plain",
                {"target": "notes2.md", "file": file, "scenario_id": "odd"},
                file=file,
                section="conformance tests",
                scenario_id="odd",
            ),
        ],
    )


def test_scenario_text_for_another_target(scenario):
    scenario.write_all(
        {
            "main.plain": ALONE
            + "***functional specs***\n\n# entry-point\n:Implementation: has an entry point, see [the notes](notes.md).\n",
            "notes.md": "Notes.\n",
            "other.md": "Other notes.\n",
            "tests/main/entry-point.plain": HEAD + "# runs\nIt reads [the notes](other.md).\n\n***acceptance tests***\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_findings(
        result,
        [
            scenario.finding("same-link-text-for-two-files", {"text": "the notes", "target": "notes.md"}),
            scenario.finding("same-link-text-for-two-files", {"text": "the notes", "target": "other.md"}),
        ],
    )


def test_scenario_target_under_second_text(scenario):
    scenario.write_all(
        {
            "main.plain": ALONE
            + "***functional specs***\n\n# entry-point\n:Implementation: has an entry point, see [the notes](notes.md).\n",
            "notes.md": "Notes.\n",
            "tests/main/entry-point.plain": HEAD + "# runs\nIt reads [the other notes](notes.md).\n\n***acceptance tests***\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_findings(
        result,
        [
            scenario.finding("same-file-under-two-link-texts", {"text": "the notes", "target": "notes.md"}),
            scenario.finding("same-file-under-two-link-texts", {"text": "the other notes", "target": "notes.md"}),
        ],
    )
