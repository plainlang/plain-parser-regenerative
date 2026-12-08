# conformance tests of test-file:test-file-sections
from plain_parser import read_test_file

P = "tests/main/entry-point.plain"
FRONT = "---\nmodule: main\nfunc_id: entry-point\n---\n"
WELL = FRONT + "\n***conformance tests***\n\n# runs\nIt runs.\n\n***acceptance tests***\n"


def _run(tmp_path, text):
    res = read_test_file(P, text, [str(tmp_path)])
    found = sorted(((f.name, f.fields, f.about) for f in res.findings), key=repr)
    return res, found


def _expect(found, exp):
    exp = sorted(exp, key=repr)
    assert found == exp, f"expected {exp}, got {found}"


# conformance scenario empty-sections of test-file:test-file-sections
def test_empty_sections(tmp_path):
    text = FRONT + "\n***conformance tests***   \t\n\n***acceptance tests***\n"
    res, found = _run(tmp_path, text)
    _expect(found, [])
    assert res.conformance_tests == [] and res.acceptance_tests == [], (
        res.conformance_tests, res.acceptance_tests)


# conformance scenario invalid-section of test-file:test-file-sections
def test_invalid_section(tmp_path):
    text = FRONT + "\n***conformance tests***\n\n# runs\nIt runs.\n\n***acceptence tests***\n"
    res, found = _run(tmp_path, text)
    _expect(found, [("unknown-test-file-section", {"raw": "***acceptence tests***"},
                     {"file": P, "section": "conformance tests"})])
    assert res.conformance_tests is None and res.acceptance_tests is None


# conformance scenario duplicate-section of test-file:test-file-sections
def test_duplicate_section(tmp_path):
    _, found = _run(tmp_path, WELL + "\n***conformance tests***\n")
    _expect(found, [("duplicate-test-file-section", {"heading": "conformance tests"},
                     {"file": P, "section": "acceptance tests"})])


# conformance scenario acceptance-before-conformance of test-file:test-file-sections
def test_acceptance_before_conformance(tmp_path):
    text = FRONT + "\n***acceptance tests***\n\n***conformance tests***\n"
    _, found = _run(tmp_path, text)
    _expect(found, [("test-file-sections-out-of-order", {}, {"file": P})])


# conformance scenario missing-acceptance-section of test-file:test-file-sections
def test_missing_acceptance_section(tmp_path):
    text = FRONT + "\n***conformance tests***\n\n# runs\nIt runs.\n"
    _, found = _run(tmp_path, text)
    _expect(found, [("missing-test-file-section", {"heading": "acceptance tests"},
                     {"file": P})])


# conformance scenario frontmatter-only of test-file:test-file-sections
def test_frontmatter_only(tmp_path):
    _, found = _run(tmp_path, FRONT)
    _expect(found, [("missing-test-file-section", {"heading": "conformance tests"}, {"file": P}),
                    ("missing-test-file-section", {"heading": "acceptance tests"}, {"file": P})])


# acceptance scenario acceptance-section-only of test-file:test-file-sections
def test_acceptance_section_only(tmp_path):
    text = FRONT + "\n***acceptance tests***\n\n# runs\nIt runs.\n"
    _, found = _run(tmp_path, text)
    _expect(found, [("test-file-sections-out-of-order", {}, {"file": P})])
