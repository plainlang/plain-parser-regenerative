# conformance tests of test-file:scenario-comment-rule
from plain_parser import read_test_file

P = "tests/main/entry-point.plain"
FRONT = "---\nmodule: main\nfunc_id: entry-point\n---\n"


def _run(tmp_path, text):
    return read_test_file(P, text, [str(tmp_path)])


def _found(res, with_line=False):
    out = [(f.name, f.fields, f.about) + ((f.line,) if with_line else ()) for f in res.findings]
    return sorted(out, key=repr)


# conformance scenario comment-above-heading of test-file:scenario-comment-rule
def test_comment_above_heading(tmp_path):
    text = FRONT + "\n***conformance tests***\n\n> A note.\n# runs\nIt runs.\n\n***acceptance tests***\n"
    res = _run(tmp_path, text)
    assert res.findings == [], res.findings
    got = [s["id"] for s in res.conformance_tests]
    assert got == ["runs"], f"expected ['runs'], got {res.conformance_tests}"


# conformance scenario comment-above-section-line of test-file:scenario-comment-rule
def test_comment_above_section_line(tmp_path):
    text = (FRONT + "> Smoke tests.\n***conformance tests***\n\n# runs\nIt runs.\n\n> A note.\n## Sub\n\n"
            "> Last note.\n***\n\n***acceptance tests***\n")
    res = _run(tmp_path, text)
    c = {"file": P, "section": "conformance tests"}
    exp = sorted([
        ("test-file-line-joined-to-comment", {}, {"file": P}),
        ("test-file-line-joined-to-comment", {}, dict(c, scenario_id="runs")),
        ("unknown-test-file-section", {"raw": "***"}, c),
    ], key=repr)
    assert _found(res) == exp, f"expected {exp}, got {_found(res)}"


# conformance scenario bullet-and-break-under-comments of test-file:scenario-comment-rule
def test_bullet_and_break_under_comments(tmp_path):
    text = (FRONT + "\n***conformance tests***\n\n# runs\nIt runs.\n\n> A note.\n- It prints a line.\n\n"
            "> Another note.\n---\n\n> A third note.\n<div>x</div>\n\n***acceptance tests***\n")
    res = _run(tmp_path, text)
    assert res.findings == [], res.findings
    exp = [{"id": "runs", "text": "It runs.\n\n- It prints a line.\n\n---\n\n<div>x</div>"}]
    got = [{"id": s["id"], "text": s["text"]} for s in res.conformance_tests]
    assert got == exp, f"expected {exp}, got {got}"


# conformance scenario joined-lines of test-file:scenario-comment-rule
def test_joined_lines(tmp_path):
    (tmp_path / "steps.txt").write_text("> A note.\nIt continues the note.\n")
    text = (FRONT + "\n***conformance tests***\n\n# runs\n{% include \"steps.txt\" %}\n"
            "> Another note.\nIt goes on.\n\n***acceptance tests***\n")
    res = _run(tmp_path, text)
    about = {"file": P, "section": "conformance tests", "scenario_id": "runs"}
    exp = sorted([
        ("test-file-line-joined-to-comment", {}, about, 9),
        ("test-file-line-joined-to-comment", {}, about, 11),
    ], key=repr)
    assert _found(res, True) == exp, f"expected {exp}, got {_found(res, True)}"


# acceptance scenario joined-lines-hide-own-fault of test-file:scenario-comment-rule
def test_joined_lines_hide_own_fault(tmp_path):
    text = (FRONT + "> Smoke tests.\nThese are smoke tests.\n\n> Another note.\n***conformance test***\n\n"
            "***conformance tests***\n\n> A note.\nSmoke tests.\n# runs\nIt runs.\n\n***acceptance tests***\n")
    res = _run(tmp_path, text)
    exp = sorted([
        ("test-file-line-joined-to-comment", {}, {"file": P}),
        ("test-file-line-joined-to-comment", {}, {"file": P}),
        ("test-file-line-joined-to-comment", {}, {"file": P, "section": "conformance tests"}),
    ], key=repr)
    assert _found(res) == exp, f"expected {exp}, got {_found(res)}"
