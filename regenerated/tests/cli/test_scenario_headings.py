# conformance tests of test-file:scenario-headings
from plain_parser import read_test_file

P = "tests/main/entry-point.plain"
FRONT = "---\nmodule: main\nfunc_id: entry-point\n---\n"


def _run(tmp_path, text):
    res = read_test_file(P, text, [str(tmp_path)])
    found = sorted(((f.name, f.fields, f.about) for f in res.findings), key=repr)
    return res, found


def _expect(found, exp):
    exp = sorted(exp, key=repr)
    assert found == exp, f"expected {exp}, got {found}"


# conformance scenario one-scenario-read of test-file:scenario-headings
def test_one_scenario_read(tmp_path):
    text = FRONT + "\n***conformance tests***\n\n# runs  \t\nIt runs.\n\n***acceptance tests***\n"
    res, found = _run(tmp_path, text)
    _expect(found, [])
    assert [s["id"] for s in res.conformance_tests] == ["runs"], res.conformance_tests
    assert res.acceptance_tests == [], res.acceptance_tests


# conformance scenario duplicate-in-file of test-file:scenario-headings
def test_duplicate_in_file(tmp_path):
    text = (FRONT + "\n***conformance tests***\n\n# runs\nIt runs.\n\n"
            "***acceptance tests***\n\n# runs\nIt runs again.\n")
    _, found = _run(tmp_path, text)
    _expect(found, [("duplicate-scenario-id", {"scenario_id": "runs"},
                     {"file": P, "section": "acceptance tests", "scenario_id": "runs"})])


# conformance scenario text-before-first-heading of test-file:scenario-headings
def test_text_before_first_heading(tmp_path):
    text = (FRONT + "\n***conformance tests***\n\n## runs\nIt runs.\n# runs\nIt runs.\n\n"
            "***acceptance tests***\n\n # walks\nIt walks.\n# walks\nIt walks.\n")
    _, found = _run(tmp_path, text)
    _expect(found, [
        ("content-before-first-scenario", {"heading": "conformance tests", "raw": "## runs"},
         {"file": P, "section": "conformance tests"}),
        ("content-before-first-scenario", {"heading": "acceptance tests", "raw": " # walks"},
         {"file": P, "section": "acceptance tests"}),
    ])


# conformance scenario bare-hash-heading of test-file:scenario-headings
def test_bare_hash_heading(tmp_path):
    text = (FRONT + "\n***conformance tests***\n\n#\nIt runs.\n\n# Walks\nIt walks.\n\n"
            "# Walks\nIt walks again.\n\n***acceptance tests***\n")
    _, found = _run(tmp_path, text)
    a = {"file": P, "section": "conformance tests"}
    _expect(found, [("invalid-scenario-id", {"raw": ""}, a),
                    ("invalid-scenario-id", {"raw": "Walks"}, a),
                    ("invalid-scenario-id", {"raw": "Walks"}, a)])
