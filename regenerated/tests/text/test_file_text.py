"""Conformance tests of the functionality file-text."""

MAIN_LINES = [
    "***implementation reqs***",
    "",
    "- :Implementation: is built from this module alone.",
    "",
    "***functional specs***",
    "",
    "# entry-point",
    ":Implementation: has an entry point.",
]


def test_mixed_line_endings(scenario):
    ends = ["\r\n", "\r\n", "\r\n", "\r", "\r", "\r", "\n", "\n"]
    scenario.write("main.plain", "".join(line + end for line, end in zip(MAIN_LINES, ends)))
    result = scenario.read()
    scenario.check_text(result, "\n".join(MAIN_LINES) + "\n")
    scenario.check_findings(result, [])


def test_base64_run_below_limit(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED[:-1] + " " + "A" * 8191 + "\n")
    scenario.check_findings(scenario.read(), [])


def test_base64_blob(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED[:-1] + " " + "A" * 8192 + "\n")
    scenario.check_findings(
        scenario.read(),
        [{"name": "base64-data-in-plain-file", "fields": {"length": 8192}, "about": {"file": "main.plain"}}],
    )


def test_data_uri_counted(scenario):
    scenario.write(
        "main.plain", scenario.WELL_FORMED[:-1] + " data:image/png;base64," + "A" * 8192 + "==" + "\n"
    )
    scenario.check_findings(
        scenario.read(),
        [{"name": "base64-data-in-plain-file", "fields": {"length": 8216}, "about": {"file": "main.plain"}}],
    )
