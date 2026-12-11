"""Conformance tests of the functionality test-file-header."""

BODY = "\n***conformance tests***\n\n# runs\nIt runs.\n\n***acceptance tests***\n"


def test_invalid_frontmatter(scenario):
    result = scenario.read_text_of("---\nmodule: [main\nfunc_id: entry-point\n---\n" + BODY)
    scenario.check_findings(result, [scenario.finding("test-file-frontmatter-not-yaml")])


def test_missing_func_id(scenario):
    result = scenario.read_text_of("---\nmodule: main\n---\n" + BODY)
    scenario.check_findings(result, [scenario.finding("test-file-without-module-and-func-id")])


def test_extra_key(scenario):
    result = scenario.read_text_of(
        "---\nmodule: main\nfunc_id: entry-point\nowner: ana\ndescription: Smoke tests.\n---\n" + BODY
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("test-file-unknown-frontmatter-key", {"key": "owner"}),
            scenario.finding("test-file-unknown-frontmatter-key", {"key": "description"}),
        ],
    )


def test_empty_func_id(scenario):
    result = scenario.read_text_of('---\nmodule: main\nfunc_id: ""\n---\n' + BODY)
    scenario.check_findings(result, [scenario.finding("test-file-empty-frontmatter-key", {"key": "func_id"})])


def test_no_frontmatter(scenario):
    result = scenario.read_text_of(BODY.lstrip("\n"))
    scenario.check_findings(result, [scenario.finding("test-file-without-module-and-func-id")])


def test_spaces_only_module(scenario):
    result = scenario.read_text_of('---\nmodule: "  "\nfunc_id: entry-point\n---\n' + BODY)
    scenario.check_findings(result, [scenario.finding("test-file-empty-frontmatter-key", {"key": "module"})])


def test_list_value_is_empty_key(scenario):
    result = scenario.read_text_of("---\nmodule: [main]\nfunc_id: entry-point\n---\n" + BODY)
    scenario.check_findings(result, [scenario.finding("test-file-empty-frontmatter-key", {"key": "module"})])


def test_duplicate_key(scenario):
    result = scenario.read_text_of("---\nmodule: main\nmodule: main\nfunc_id: entry-point\n---\n" + BODY)
    scenario.check_findings(result, [scenario.finding("test-file-frontmatter-not-yaml")])


def test_padded_values(scenario):
    result = scenario.read_text_of('---\nmodule: " main"\nfunc_id: 5\n---\n' + BODY)
    scenario.check_result(result, {"module": "main", "func_id": "5"})
    scenario.check_findings(result, [])
