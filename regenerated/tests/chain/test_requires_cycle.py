"""Conformance tests of the functionality requires-cycle."""

ALONE = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
ENTRY = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def module(rule, step, requires):
    return (
        "---\nrequires:\n"
        + "".join(f"  - {name}\n" for name in requires)
        + "---\n"
        + f"***implementation reqs***\n\n- :Implementation: follows the {rule} rule.\n\n"
        + f"***functional specs***\n\n# {step}-step\n:Implementation: does the {step} step.\n"
    )


def test_circular_requires(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - first\n---\n" + ALONE + ENTRY,
            "first.plain": module("first", "first", ["second"]),
            "second.plain": module("second", "second", ["first"]),
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding("circular-requires", {"module": "second"}, file="first.plain"),
            scenario.finding("circular-requires", {"module": "first"}, file="second.plain"),
        ],
    )


def test_cycle_through_entry(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - mid\n---\n" + ALONE + ENTRY,
            "mid.plain": module("middle", "middle", ["main"]),
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding("circular-requires", {"module": "mid"}),
            scenario.finding("circular-requires", {"module": "main"}, file="mid.plain"),
        ],
    )
