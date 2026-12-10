"""Conformance tests of the functionality required-concepts."""

ALONE = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
ENTRY = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def requiring(*concepts, item="- :Implementation: handles each <Task>.", imports=()):
    front = "---\n"
    if imports:
        front += "import:\n" + "".join(f"  - {name}\n" for name in imports)
    if concepts:
        front += "required_concepts:\n" + "".join(f'  - "{concept}"\n' for concept in concepts)
    front += "---\n"
    return front + f"***implementation reqs***\n\n{item}\n"


def test_required_concept_defined_by_import(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - shared\n  - glossary\n---\n" + ALONE + ENTRY,
            "shared.plain": requiring("<Task>"),
            "glossary.plain": "***definitions***\n\n- <Task> is a unit of work.\n\n"
            "***implementation reqs***\n\n- :Implementation: follows the glossary rule.\n",
        }
    )
    result = scenario.project("main.plain")
    scenario.check_result(
        result,
        {
            "modules": [{"name": "main", "tree": {"definitions": [{"markdown": "- <Task> is a unit of work."}]}}],
            "findings": [],
        },
    )


def test_own_required_concepts_not_checked(scenario):
    scenario.write("main.plain", '---\nrequired_concepts:\n  - "<Board>"\n---\n' + ALONE + ENTRY)
    result = scenario.project("main.plain")
    scenario.check_result(result, {"modules": [{"name": "main"}], "findings": []})
    assert [module["name"] for module in result.modules] == ["main"]


def test_missing_required_concepts(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - shared\n---\n" + ALONE + ENTRY,
            "shared.plain": requiring("<Task>", "<Board>", item="- :Implementation: handles each <Task> on a <Board>."),
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [scenario.finding("required-concept-not-defined", {"concepts": ["<Task>", "<Board>"]})],
    )


def test_one_definition_two_requirements(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - first\n  - second\n---\n***definitions***\n\n- <Task> is a unit of work.\n\n"
            + ALONE
            + ENTRY,
            "first.plain": requiring("<Task>"),
            "second.plain": requiring("<Task>", item="- :Implementation: stores each <Task>."),
        }
    )
    result = scenario.project("main.plain")
    scenario.check_result(result, {"modules": [{"name": "main"}], "findings": []})


def test_required_by_two_imports_listed_once(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - first\n  - second\n---\n" + ALONE + ENTRY,
            "first.plain": requiring("<Task>"),
            "second.plain": requiring("<Task>", item="- :Implementation: stores each <Task>."),
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [scenario.finding("required-concept-not-defined", {"concepts": ["<Task>"]})],
    )
