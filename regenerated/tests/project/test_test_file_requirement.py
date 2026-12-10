"""Conformance tests of the functionality test-file-requirement."""

FS = "functional specs"


def test_empty_file_satisfies(scenario):
    scenario.write_all(
        {
            "main.plain": scenario.WELL_FORMED,
            "tests/main/entry-point.plain": "---\nmodule: main\nfunc_id: entry-point\n---\n\n"
            "***conformance tests***\n\n***acceptance tests***\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"], require=True)
    scenario.check_result(
        result,
        {
            "modules": [{"name": "main"}],
            "test files": [{"name": "tests/main/entry-point.plain", "module": "main", "func_id": "entry-point"}],
            "resources": {},
            "findings": [],
        },
    )


def test_every_missing_file(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - base\n---\n"
            "***implementation reqs***\n\n- :Implementation: is built from this module alone, see [notes](a.md) and [notes](b.md).\n\n"
            "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
            "base.plain": "***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n\n"
            "# base-check\n:Implementation: checks the base step.\n",
            "a.md": "A.\n",
            "b.md": "B.\n",
            "tests/t.plain": "---\nmodule: main\nfunc_id: [entry-point]\n---\n\n***conformance tests***\n\n# runs\nIt runs.\n\n***acceptance tests***\n",
            "tests/base/base-check.plain": "---\nmodule: base\nfunc_id: base-check\n---\n\n***conformance tests***\n\n# checks\nIt checks.\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"], require=True)
    scenario.check_findings(
        result,
        [
            scenario.finding("functionality-without-test-file", file="base.plain", section=FS, func_id="base-step"),
            scenario.finding("functionality-without-test-file", file="main.plain", section=FS, func_id="entry-point"),
            scenario.finding("test-file-empty-frontmatter-key", {"key": "func_id"}, file="tests/t.plain"),
            scenario.finding(
                "missing-test-file-section", {"heading": "acceptance tests"}, file="tests/base/base-check.plain"
            ),
            scenario.finding("same-link-text-for-two-files", {"text": "notes", "target": "a.md"}),
            scenario.finding("same-link-text-for-two-files", {"text": "notes", "target": "b.md"}),
        ],
    )


def test_walk_fault_hides_test_files(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - common\nrequires:\n  - base\n---\n"
            "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
            "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
            "common.plain": "***implementation reqs***\n\n- :Implementation: follows the common rule, see [notes](notes.md).\n",
            "tests/t.plain": "---\nmodule: main\nfunc_id: nope\n---\n\n***conformance tests***\n\n"
            "# runs\nIt reads [the notes](gone.md).\n\n***acceptance tests***\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"], require=True)
    scenario.check_findings(
        result,
        [
            scenario.finding("module-not-found", {"module": "base"}),
            scenario.finding(
                "link-target-not-found",
                {"target": "notes.md", "directories": scenario.dirs_given},
                file="common.plain",
                section="implementation reqs",
                item=1,
            ),
        ],
    )
