# conformance tests of test-file:scenario-link-recording
from plain_parser import read_test_file

P = "tests/main/entry-point.plain"
FRONT = "---\nmodule: main\nfunc_id: entry-point\n---\n"


def _run(tmp_path, text):
    return read_test_file(P, text, [str(tmp_path)])


# conformance scenario link-recorded-and-replaced of test-file:scenario-link-recording
def test_link_recorded_and_replaced(tmp_path):
    text = (FRONT + '{% assign t = "the table" %}\n***conformance tests***\n\n# runs\n'
            'It reads [the notes](notes.md), [the plan](plan.md "Plan") and '
            '[{{ t | code_variable }}](table.json).\n\n***acceptance tests***\n')
    res = _run(tmp_path, text)
    exp = [{
        "id": "runs",
        "text": "It reads `[resource]the notes`, `[resource]the plan` and `[resource]the table`.",
        "linked_resources": [
            {"text": "the notes", "target": "notes.md"},
            {"text": "the plan", "target": "plan.md"},
            {"text": "the table", "target": "table.json"},
        ],
    }]
    assert res.findings == [], res.findings
    assert res.conformance_tests == exp, f"expected {exp}, got {res.conformance_tests}"


# conformance scenario fenced-link-not-recorded of test-file:scenario-link-recording
def test_fenced_link_not_recorded(tmp_path):
    text = (FRONT + "\n***conformance tests***\n\n# runs\nIt prints:\n\n```\n"
            "See [missing](missing.md).\n```\n\n***acceptance tests***\n")
    res = _run(tmp_path, text)
    exp = [{"id": "runs", "text": "It prints:\n\n```\nSee [missing](missing.md).\n```",
            "linked_resources": []}]
    assert res.findings == [], res.findings
    assert res.conformance_tests == exp, f"expected {exp}, got {res.conformance_tests}"


# conformance scenario comment-link-not-recorded of test-file:scenario-link-recording
def test_comment_link_not_recorded(tmp_path):
    text = (FRONT + "\n***conformance tests***\n\n# runs\nIt runs.\n"
            "> See [missing](missing.md).\n\n***acceptance tests***\n")
    res = _run(tmp_path, text)
    exp = [{"id": "runs", "text": "It runs.", "linked_resources": []}]
    assert res.findings == [], res.findings
    assert res.conformance_tests == exp, f"expected {exp}, got {res.conformance_tests}"


# conformance scenario indented-line-is-code of test-file:scenario-link-recording
def test_indented_line_is_code(tmp_path):
    text = (FRONT + "\n***conformance tests***\n\n# runs\nIt runs:\n\n"
            "    See [the notes](notes.md).\n\nIt reads [the guide][g].\n\n[g]: guide.md\n\n"
            "***acceptance tests***\n")
    res = _run(tmp_path, text)
    assert res.findings == [], res.findings
    assert len(res.conformance_tests) == 1, res.conformance_tests
    got = res.conformance_tests[0]["linked_resources"]
    exp = [{"text": "the guide", "target": "guide.md"}]
    assert got == exp, f"expected {exp}, got {got}"


# conformance scenario whole-result-shape of test-file:scenario-link-recording
def test_whole_result_shape(tmp_path):
    text = (FRONT + "\n***conformance tests***\n\n# runs\nIt runs.\n\n***acceptance tests***\n")
    res = _run(tmp_path, text)
    parts = {k: v for k, v in vars(res).items() if v is not None}
    exp = {
        "module": "main",
        "func_id": "entry-point",
        "conformance_tests": [{"id": "runs", "text": "It runs.", "linked_resources": []}],
        "acceptance_tests": [],
        "findings": [],
    }
    assert parts == exp, f"expected {exp}, got {parts}"
