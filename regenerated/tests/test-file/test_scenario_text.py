# conformance tests of test-file:scenario-text
from plain_parser import read_test_file

P = "tests/main/entry-point.plain"
FRONT = "---\nmodule: main\nfunc_id: entry-point\n---\n"


def _run(tmp_path, body, files=None):
    for n, t in (files or {}).items():
        (tmp_path / n).write_text(t)
    res = read_test_file(P, FRONT + body, [str(tmp_path)])
    return res, sorted(((f.name, f.fields, f.about) for f in res.findings), key=repr)


# conformance scenario scenario-text-read of test-file:scenario-text
def test_scenario_text_read(tmp_path):
    res, found = _run(tmp_path, "\n***conformance tests***\n\n# runs\n> A note.\n\nIt runs.\n\nIt exits.\n\n\n***acceptance tests***\n")
    assert found == [], found
    assert res.conformance_tests == [
        {"id": "runs", "text": "It runs.\n\nIt exits.", "linked_resources": []}], res.conformance_tests


# conformance scenario comment-between-paragraphs of test-file:scenario-text
def test_comment_between_paragraphs(tmp_path):
    res, found = _run(tmp_path, "\n***conformance tests***\n\n# runs\nIt runs.\n> A note.\n\nIt exits.\n\n***acceptance tests***\n")
    assert found == [], found
    assert len(res.conformance_tests) == 1
    s = res.conformance_tests[0]
    assert (s["id"], s["text"]) == ("runs", "It runs.\n\nIt exits."), s


# conformance scenario code-variable-in-scenario of test-file:scenario-text
def test_code_variable_in_scenario(tmp_path):
    body = ('\n***conformance tests***\n\n# runs\nRun {% include "entry.liquid", main_file: "app.py" %} and see hello.\n\n***acceptance tests***\n')
    res, found = _run(tmp_path, body, {"entry.liquid": "{{ main_file | code_variable }}\n"})
    assert found == [], found
    assert len(res.conformance_tests) == 1
    s = res.conformance_tests[0]
    assert s["id"] == "runs" and s["text"] == "Run {{ main_file }} and see hello.", s
    assert s["code_variables"] == [{"name": "main_file", "value": "app.py"}], s


# conformance scenario comment-only-scenario of test-file:scenario-text
def test_comment_only_scenario(tmp_path):
    _, found = _run(tmp_path, "\n***conformance tests***\n\n# runs\n> A note.\n\n***acceptance tests***\n")
    exp = [("scenario-without-text", {"scenario_id": "runs"},
            {"file": P, "section": "conformance tests", "scenario_id": "runs"})]
    assert found == exp, f"expected {exp}, got {found}"


# conformance scenario bad-id-and-empty-text of test-file:scenario-text
def test_bad_id_and_empty_text(tmp_path):
    _, found = _run(tmp_path, "\n***conformance tests***\n\n# Runs\n\n***acceptance tests***\n")
    exp = sorted([
        ("invalid-scenario-id", {"raw": "Runs"}, {"file": P, "section": "conformance tests"}),
        ("scenario-without-text", {"scenario_id": "Runs"}, {"file": P, "section": "conformance tests"}),
    ], key=repr)
    assert found == exp, f"expected {exp}, got {found}"
