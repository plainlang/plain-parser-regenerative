"""Conformance tests of the functionality definition-items."""


def test_names_not_concept_tokens(scenario):
    result = scenario.read_text_of(
        scenario.concepts(
            '{% assign n = "Bad name" %}\n'
            "***definitions***\n"
            "\n"
            "- :{{ n | code_variable }}: is a unit of work.\n"
            "\n"
            "- <Task>,:My Job:,\n"
            "  :Tâche: are units of work.\n"
            "  - :Not checked: is a second definition.\n"
            "\n"
            "***implementation reqs***\n"
            "\n"
            "- :Implementation: is built from this module alone.\n"
            "\n"
            "***functional specs***\n"
            "\n"
            "# entry-point\n"
            ":Implementation: has an entry point.\n"
        )
    )
    name = "invalid-concept-name"
    scenario.check_findings(
        result,
        [
            scenario.finding(name, {"candidate": ":Bad name:"}, section="definitions", item=1),
            scenario.finding(name, {"candidate": ":My Job:"}, section="definitions", item=2),
            scenario.finding(name, {"candidate": ":Tâche:"}, section="definitions", item=2),
        ],
    )
