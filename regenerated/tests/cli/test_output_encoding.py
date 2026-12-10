"""Conformance tests of the functionality output-encoding."""


def test_ascii_standard_output(scenario):
    scenario.write(
        "main.plain",
        "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point, café.\n",
    )
    run = scenario.run("parse", "main.plain", PYTHONIOENCODING="ascii")
    assert (run.code, run.err) == (0, "")
    assert "café" in run.out.decode("utf-8")
    assert run.document()["modules"][0]["tree"]["functional specs"][0]["markdown"].endswith("café.")
