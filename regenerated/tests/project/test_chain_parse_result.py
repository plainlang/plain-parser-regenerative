# conformance tests of chain:chain-parse-result
from plain_parser import read_project


# conformance scenario required-modules-both-reported of chain:chain-parse-result
def test_required_modules_both_reported(tmp_path):
    files = {
        "main.plain": "---\nrequires:\n  - middle\n  - upper\n---\n***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
        "upper.plain": "---\nrequires:\n  - middle\n---\n***functional specs***\n\n# upper-step\n:Implementation: does the upper step.\n",
        "middle.plain": "---\nrequires:\n  - base\n---\n***implementation reqs***\n\n- :Implementation: follows the middle rule.\n\n***functional specs***\n\n# middle-step\n:Implementation: does the middle step.\n",
        "base.plain": "***implementation reqs***\n\n- :Implementation: follows the base rule.\n",
    }
    for n, t in files.items():
        (tmp_path / n).write_text(t)
    res = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)
    got = sorted(((f.name, f.fields, f.about) for f in res.findings), key=repr)
    exp = sorted([
        ("missing-functional-specs", {}, {"file": "base.plain"}),
        ("missing-implementation-reqs", {}, {"file": "upper.plain"}),
    ], key=repr)
    assert got == exp, (exp, got)
