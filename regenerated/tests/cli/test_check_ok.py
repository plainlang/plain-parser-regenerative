"""Conformance tests of the functionality check-ok."""


def test_ok_line(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED)
    run = scenario.run("check", "./main.plain")
    assert (run.code, run.out, run.err) == (0, b"./main.plain: OK\n", "")
