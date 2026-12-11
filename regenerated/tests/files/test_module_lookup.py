"""Conformance tests of the functionality module-lookup."""

ENTRY_TREE = {
    "functional specs": [{"id": "entry-point", "markdown": ":Implementation: has an entry point."}]
}


def test_lookup_module_directory_first(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED)
    scenario.write("templates/main.plain", scenario.WELL_FORMED[:-1] + " It is read from the template directory.\n")
    result = scenario.project("main.plain", scenario.dirs(".", "templates"))
    scenario.check_result(result, {"modules": [{"name": "main", "tree": ENTRY_TREE}], "findings": []})


def test_module_name_without_directories(scenario):
    scenario.write("specs/main.plain", scenario.WELL_FORMED[:-1] + " It is read from specs.\n")
    scenario.write("templates/main.plain", scenario.WELL_FORMED)
    result = scenario.project("specs/main.plain", scenario.dirs("templates"))
    scenario.check_result(result, {"modules": [{"name": "main", "tree": ENTRY_TREE}], "findings": []})


def test_wrong_suffix(scenario):
    result = scenario.project("main.txt", scenario.dirs("."))
    scenario.check_findings(result, [scenario.finding("file-extension-not-plain", {"suffix": ".txt"}, file="main.txt")])
    scenario.check_modules(result, None)


def test_no_suffix(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED)
    result = scenario.project("main")
    scenario.check_findings(result, [scenario.finding("file-extension-not-plain", {"suffix": ""}, file="main")])


def test_only_suffix(scenario):
    scenario.write(".plain", scenario.WELL_FORMED)
    result = scenario.project(".plain", scenario.dirs("."))
    scenario.check_findings(result, [scenario.finding("file-extension-not-plain", {"suffix": ""}, file=".plain")])


def test_missing_module(scenario):
    result = scenario.project("main.plain", scenario.dirs("."))
    scenario.check_findings(result, [scenario.finding("module-not-found", {"module": "main"})])
    scenario.check_modules(result, None)
