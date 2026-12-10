"""Conformance tests of the functionality test-file-binding."""

TEST_FILE = (
    "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n# runs\nIt runs.\n\n***acceptance tests***\n"
)


def test_binds_to_required_module(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - lib/base\n---\n"
            "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
            "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
            "lib/base.plain": "***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
            "tests/base/base-step.plain": "---\nmodule: lib/base\nfunc_id: base-step\n---\n\n"
            "***conformance tests***\n\n# runs\nIt runs.\n\n***acceptance tests***\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_result(
        result,
        {
            "modules": [
                {
                    "name": "lib/base",
                    "tree": {"functional specs": [{"id": "base-step", "conformance_tests": [{"id": "runs", "text": "It runs."}]}]},
                },
                {"name": "main"},
            ],
            "test files": [{"name": "tests/base/base-step.plain", "module": "lib/base", "func_id": "base-step"}],
            "resources": {},
            "findings": [],
        },
    )


def test_other_module_passed_over(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED)
    scenario.write("tests/other/step.plain", "---\nmodule: other\nfunc_id: step\n---\nNot read {% if %}.\n")
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_result(
        result, {"modules": [{"name": "main"}], "test files": [], "resources": {}, "findings": []}
    )


def test_other_module_extra_key(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED)
    scenario.write("tests/other/step.plain", "---\nmodule: other\nfunc_id: step\nowner: someone\n---\nNot read.\n")
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_findings(
        result,
        [scenario.finding("test-file-unknown-frontmatter-key", {"key": "owner"}, file="tests/other/step.plain")],
    )


def test_func_id_not_string(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED)
    scenario.write("tests/main/entry-point.plain", TEST_FILE.replace("func_id: entry-point", "func_id: 5"))
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_findings(
        result,
        [
            scenario.finding(
                "test-file-for-missing-functionality",
                {"file": "tests/main/entry-point.plain", "module": "main", "func_id": "5"},
                file="tests/main/entry-point.plain",
            )
        ],
    )


def test_no_tree_no_binding(scenario):
    scenario.write(
        "main.plain",
        "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\nStray paragraph.\n\n"
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
    )
    scenario.write(
        "tests/t.plain",
        "---\nmodule: main\nfunc_id: nope\n---\n\n***conformance tests***\n\n# runs\nIt runs each <Task>.\n\n***acceptance tests***\n",
    )
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_findings(
        result,
        [scenario.finding("text-outside-functional-specs", {"raw": "Stray paragraph."}, section="implementation reqs")],
    )
