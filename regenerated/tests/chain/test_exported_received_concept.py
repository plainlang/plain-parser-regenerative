"""Conformance tests of the functionality exported-received-concept."""


def test_export_received(scenario):
    scenario.write_all(
        {
            "main.plain": '---\nrequires:\n  - base\nexported_concepts:\n  - "<Task>"\n---\n'
            "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
            "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
            "base.plain": '---\nexported_concepts:\n  - "<Task>"\n---\n'
            "***definitions***\n\n- <Task> is a unit of work.\n\n"
            "***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"), [scenario.finding("undefined-concept-exported", {"concept": "<Task>"})]
    )
