# conformance tests of test-file:test-file-preamble
from plain_parser import read_test_file

P = "tests/main/entry-point.plain"
FRONT = "---\nmodule: main\nfunc_id: entry-point\n---\n"


def _run(tmp_path, text):
    res = read_test_file(P, text, [str(tmp_path)])
    return res, sorted(((f.name, f.fields, f.about, f.line) for f in res.findings), key=repr)


# conformance scenario comment-ahead-of-first-section of test-file:test-file-preamble
def test_comment_ahead(tmp_path):
    text = FRONT + ("> Scenarios of the entry point.\n\n***conformance tests***\n\n"
                    "# runs\nIt runs.\n\n***acceptance tests***\n")
    res, found = _run(tmp_path, text)
    assert found == [], found
    assert [s["id"] for s in res.conformance_tests] == ["runs"], res.conformance_tests


# conformance scenario scenario-before-first-section of test-file:test-file-preamble
def test_scenario_before(tmp_path):
    text = FRONT + "\n# Runs\nIt runs.\n\n***conformance tests***\n\n***acceptance tests***\n"
    _, found = _run(tmp_path, text)
    assert [(n, f, a) for n, f, a, _ in found] == [
        ("scenario-before-first-section", {"scenario_id": "Runs"}, {"file": P})], found


# conformance scenario text-before-first-section of test-file:test-file-preamble
def test_text_before(tmp_path):
    text = FRONT + ("\nScenarios of the entry point.\nThey run.\n\n"
                    "***conformance tests***\n\n***acceptance tests***\n")
    _, found = _run(tmp_path, text)
    assert [(n, f, a) for n, f, a, _ in found] == [
        ("content-before-first-test-file-section",
         {"raw": "Scenarios of the entry point."}, {"file": P})], found


# conformance scenario section-and-preamble-lines of test-file:test-file-preamble
def test_section_and_preamble_lines(tmp_path):
    text = (FRONT + "\nStray text.\n\n***conformance tests***\n\n# runs\nIt runs.\n\n"
            "***acceptance tests***\n\n***edge cases***\n")
    _, found = _run(tmp_path, text)
    exp = sorted([
        ("content-before-first-test-file-section", {"raw": "Stray text."}, {"file": P}, 6),
        ("unknown-test-file-section", {"raw": "***edge cases***"},
         {"file": P, "section": "acceptance tests"}, 15)], key=repr)
    assert found == exp, f"expected {exp}, got {found}"
