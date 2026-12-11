"""Conformance tests of the functionality usage-errors."""


def test_unknown_option(scenario):
    scenario.usage_error(scenario.run("check", "missing.plain", "--bogus"), "--bogus")


def test_no_command(scenario):
    scenario.usage_error(scenario.run(), "command")


def test_unknown_command(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED)
    run = scenario.run("frob", "main.plain")
    assert run.code == 2 and "frob" in run.err


def test_no_file_argument(scenario):
    run = scenario.run("parse")
    assert run.code == 2 and "file" in run.err
