"""Conformance tests of the functionality check-command."""


def test_every_finding_printed(scenario):
    scenario.write_all(
        {
            "proj/main.plain": "---\nrequires:\n  - base\n---\n" + scenario.WELL_FORMED,
            "tpl/base.plain": "***implementation reqs***\n\n"
            "- :Implementation: shows [the logo](logo.dat) and follows [the notes](gone.md).\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
            "tpl/logo.dat": bytes.fromhex("89504e47fffe0001"),
        }
    )
    run = scenario.run("check", "proj/main.plain", "--template-dir", "tpl")
    assert (run.code, run.out) == (1, b"")
    folder = str(scenario.folder)
    assert scenario.findings(run) == [
        "tpl/base.plain: Plain syntax error: Link gone.md does not exist. Linked resources are looked up relative to "
        "the following directories (highest to lowest precedence):\n"
        f"    1. {folder}/proj\n"
        f"    2. {folder}/tpl",
        "tpl/logo.dat: Referenced resource 'logo.dat' is a binary file. Only text files (e.g. .md, .txt, .json, .yaml) "
        "can be referenced from a .plain file.",
    ]


def test_check_prints_line(scenario):
    scenario.write(
        "main.plain",
        "***definitions***\n"
        "\n"
        "- <Task> is a unit of work.\n"
        "\n"
        "- <Task> is a job.\n"
        "\n"
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built.\n"
        "  - It follows [the notes](gone.md).\n"
        "- It uses <Ghost>.\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n",
    )
    run = scenario.run("check", "main.plain")
    assert run.code == 1 and run.out == b""
    found = scenario.findings(run, lines=True)
    assert [line.split(": ", 1)[0] for line in found] == ["main.plain", "main.plain:10", "main.plain:11"]
    assert found[0] == "main.plain: Syntax error: Concepts were defined multiple times: :Task: ."
    assert found[1].split(": ", 1)[1].startswith("Plain syntax error: Link gone.md does not exist.")
    assert found[2] == (
        "main.plain:11: Syntax error: Concept :Ghost: is not defined in the definitions. "
        "implementation reqs: - It uses :Ghost:."
    )
