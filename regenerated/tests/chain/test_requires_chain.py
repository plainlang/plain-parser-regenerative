"""Conformance tests of the functionality requires-chain."""

ALONE = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
ENTRY = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def module(rule, step, requires=()):
    front = "---\nrequires:\n" + "".join(f"  - {name}\n" for name in requires) + "---\n" if requires else ""
    return (
        front
        + f"***implementation reqs***\n\n- :Implementation: follows the {rule} rule.\n\n"
        + f"***functional specs***\n\n# {step}-step\n:Implementation: does the {step} step.\n"
    )


def main(*requires):
    return "---\nrequires:\n" + "".join(f"  - {name}\n" for name in requires) + "---\n" + ALONE + ENTRY


def names(result):
    return [module["name"] for module in result.modules]


def test_requires_parent_only(scenario):
    scenario.write_all(
        {
            "main.plain": main("middle"),
            "middle.plain": module("middle", "middle", ["root"]),
            "root.plain": module("root", "root"),
        }
    )
    result = scenario.project("main.plain")
    assert names(result) == ["root", "middle", "main"]
    scenario.check_findings(result, [])


def test_requires_ancestors_any_order(scenario):
    scenario.write_all(
        {
            "main.plain": main("middle", "root"),
            "middle.plain": module("middle", "middle", ["root"]),
            "root.plain": module("root", "root"),
        }
    )
    result = scenario.project("main.plain")
    assert names(result) == ["root", "middle", "main"]
    scenario.check_findings(result, [])


def test_requires_every_ancestor(scenario):
    scenario.write_all(
        {
            "main.plain": main("first", "second", "third"),
            "first.plain": module("first", "first"),
            "second.plain": module("second", "second", ["first"]),
            "third.plain": module("third", "third", ["first", "second"]),
        }
    )
    result = scenario.project("main.plain")
    assert names(result) == ["first", "second", "third", "main"]
    scenario.check_findings(result, [])


def test_entries_not_on_one_path(scenario):
    scenario.write_all(
        {
            "main.plain": main("left", "right", "root"),
            "left.plain": module("left", "left", ["root"]),
            "right.plain": module("right", "right"),
            "root.plain": module("root", "root"),
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"), [scenario.finding("required-modules-not-in-one-line", {"module": "right"})]
    )


def test_no_implementation_reqs_with_requires(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - base\n---\n" + ENTRY,
            "base.plain": module("base", "base"),
        }
    )
    scenario.check_findings(scenario.project("main.plain"), [scenario.finding("missing-implementation-reqs")])


def test_required_module_missing(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - [left]\n  - left\n  - gone\n---\n" + ALONE + ENTRY,
            "left.plain": module("left", "left", ["odd", "right"]),
            "odd.plain": "---\nrequires: [right\n---\n"
            "***implementation reqs***\n\n- :Implementation: follows the odd rule.\n\n"
            "***functional specs***\n\n# odd-step\n:Implementation: does the odd step.\n",
            "right.plain": module("right", "right"),
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding("import-or-requires-item-not-module-name", {"directive": "requires"}),
            scenario.finding("module-not-found", {"module": "gone"}),
            scenario.finding("frontmatter-not-yaml", file="odd.plain"),
        ],
    )
