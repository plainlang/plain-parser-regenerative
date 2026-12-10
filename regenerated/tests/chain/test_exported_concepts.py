"""Conformance tests of the functionality exported-concepts."""

TAIL = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
ALONE = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
TASK = "***definitions***\n\n- <Task> is a unit of work.\n\n"


def test_export_imported_definition(scenario):
    scenario.write_all(
        {
            "main.plain": '---\nimport:\n  - glossary\nexported_concepts:\n  - "<Task>"\n---\n' + ALONE + TAIL,
            "glossary.plain": TASK + "***implementation reqs***\n\n- :Implementation: follows the glossary rule.\n",
        }
    )
    result = scenario.project("main.plain")
    scenario.check_result(
        result,
        {"modules": [{"name": "main", "tree": {"definitions": [{"markdown": "- <Task> is a unit of work."}]}}], "findings": []},
    )


def test_export_block_list_entry(scenario):
    scenario.write("main.plain", "---\nexported_concepts:\n  - <Task>\n---\n" + TASK + ALONE + TAIL)
    result = scenario.project("main.plain")
    scenario.check_result(
        result,
        {"modules": [{"name": "main", "tree": {"definitions": [{"markdown": "- <Task> is a unit of work."}]}}], "findings": []},
    )


def test_export_undefined(scenario):
    scenario.write("main.plain", '---\nexported_concepts:\n  - "<Board>"\n---\n' + TASK + ALONE + TAIL)
    result = scenario.project("main.plain")
    scenario.check_findings(result, [scenario.finding("undefined-concept-exported", {"concept": "<Board>"})])


def test_export_predefined(scenario):
    scenario.write("main.plain", '---\nexported_concepts:\n  - ":Implementation:"\n---\n' + ALONE + TAIL)
    result = scenario.project("main.plain")
    scenario.check_findings(result, [scenario.finding("predefined-concept-exported", {"concept": ":Implementation:"})])


def test_entry_checked_no_further(scenario):
    scenario.write("main.plain", '---\nexported_concepts:\n  - "<Board> the board"\n---\n' + TASK + ALONE + TAIL)
    result = scenario.project("main.plain")
    scenario.check_findings(
        result,
        [scenario.finding("concept-list-item-not-one-concept", {"directive": "exported_concepts", "entry": "- <Board> the board"})],
    )


def test_imported_and_own_exports(scenario):
    scenario.write_all(
        {
            "main.plain": '---\nimport:\n  - glossary\nexported_concepts:\n  - "<Plan>"\n---\n' + TASK + ALONE + TAIL,
            "glossary.plain": '---\nexported_concepts:\n  - "<Board>"\n---\n'
            "***implementation reqs***\n\n- :Implementation: follows the glossary rule.\n",
        }
    )
    result = scenario.project("main.plain")
    scenario.check_findings(
        result,
        [
            scenario.finding("undefined-concept-exported", {"concept": "<Board>"}, file="glossary.plain"),
            scenario.finding("undefined-concept-exported", {"concept": "<Plan>"}),
        ],
    )


def test_unmerged_import_hides_export(scenario):
    scenario.write(
        "main.plain",
        '---\nimport:\n  - glossary\nexported_concepts:\n  - "<Task>"\n  - ":Implementation:"\n---\n' + ALONE + TAIL,
    )
    result = scenario.project("main.plain")
    scenario.check_findings(
        result,
        [
            scenario.finding("module-not-found", {"module": "glossary"}),
            scenario.finding("predefined-concept-exported", {"concept": ":Implementation:"}),
        ],
    )
