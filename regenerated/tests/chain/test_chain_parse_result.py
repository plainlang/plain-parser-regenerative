"""Conformance tests of the functionality chain-parse-result."""


def test_required_modules_both_reported(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - middle\n  - upper\n---\n"
            "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
            "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
            "upper.plain": "---\nrequires:\n  - middle\n---\n***functional specs***\n\n# upper-step\n:Implementation: does the upper step.\n",
            "middle.plain": "---\nrequires:\n  - base\n---\n"
            "***implementation reqs***\n\n- :Implementation: follows the middle rule.\n\n"
            "***functional specs***\n\n# middle-step\n:Implementation: does the middle step.\n",
            "base.plain": "***implementation reqs***\n\n- :Implementation: follows the base rule.\n",
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding("missing-functional-specs", file="base.plain"),
            scenario.finding("missing-implementation-reqs", file="upper.plain"),
        ],
    )
