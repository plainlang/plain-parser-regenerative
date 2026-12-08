# conformance tests of test-file:scenario-fences
from plain_parser import read_test_file

P = "tests/main/entry-point.plain"
FRONT = "---\nmodule: main\nfunc_id: entry-point\n---\n"


def _run(tmp_path, text):
    res = read_test_file(P, text, [str(tmp_path)])
    return res


def _found(res, with_line=False):
    out = [(f.name, f.fields, f.about) + ((f.line,) if with_line else ()) for f in res.findings]
    return sorted(out, key=repr)


# conformance scenario fence-part-of-text of test-file:scenario-fences
def test_fence_part_of_text(tmp_path):
    text = (FRONT + "\n***conformance tests***\n\n# runs\nIt prints:\n\n```\n# not-a-heading\n"
            "***not a section***\n> not a comment\n```\n\n***acceptance tests***\n")
    res = _run(tmp_path, text)
    exp = [{"id": "runs", "text": "It prints:\n\n```\n# not-a-heading\n***not a section***\n> not a comment\n```"}]
    assert res.findings == [], res.findings
    got = [{"id": s["id"], "text": s["text"]} for s in res.conformance_tests]
    assert got == exp, f"expected {exp}, got {got}"


# conformance scenario unclosed-fence of test-file:scenario-fences
def test_unclosed_fence(tmp_path):
    text = (FRONT + "\n***conformance tests***\n\n# runs\nIt prints:\n```\n# not-a-heading\n\n"
            "***acceptance tests***\n")
    res = _run(tmp_path, text)
    exp = [("scenario-code-block-not-closed", {"scenario_id": "runs"},
            {"file": P, "section": "conformance tests", "scenario_id": "runs"})]
    assert _found(res) == exp, f"expected {exp}, got {_found(res)}"


# conformance scenario heading-lines of test-file:scenario-fences
def test_heading_lines(tmp_path):
    text = (FRONT + "\n***conformance tests***\n\n# Runs\nIt runs.\n\n# walks\nIt walks.\n\n# empty\n\n"
            "***acceptance tests***\n\n# walks\nIt walks again.\n\n# open\nIt prints:\n```\n# not-a-heading\n")
    res = _run(tmp_path, text)
    c = {"file": P, "section": "conformance tests"}
    a = {"file": P, "section": "acceptance tests"}
    exp = [
        ("invalid-scenario-id", {"raw": "Runs"}, c, 8),
        ("scenario-without-text", {"scenario_id": "empty"}, dict(c, scenario_id="empty"), 14),
        ("duplicate-scenario-id", {"scenario_id": "walks"}, dict(a, scenario_id="walks"), 18),
        ("scenario-code-block-not-closed", {"scenario_id": "open"}, dict(a, scenario_id="open"), 21),
    ]
    exp = sorted(exp, key=repr)
    assert _found(res, True) == exp, f"expected {exp}, got {_found(res, True)}"
