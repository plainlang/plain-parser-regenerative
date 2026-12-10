"""Conformance tests of the functionality file-decoding."""


def test_invalid_utf8(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED[:-1].encode("utf-8") + b" It serves caf\xe9")
    result = scenario.project("main.plain")
    scenario.check_findings(result, [scenario.finding("file-not-utf8")])
    scenario.check_modules(result, None)
