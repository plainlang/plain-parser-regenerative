# conformance tests of chain:requires-cycle
from plain_parser import read_project

MAIN = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def _mod(req, rule, step):
    return (
        "---\nrequires:\n  - %s\n---\n***implementation reqs***\n\n- :Implementation: follows the %s rule.\n\n"
        "***functional specs***\n\n# %s-step\n:Implementation: does the %s step.\n" % (req, rule, step, step)
    )


def _run(tmp_path, files):
    for n, t in files.items():
        (tmp_path / n).write_text(t)
    res = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)
    return sorted(((f.name, f.fields, f.about) for f in res.findings), key=repr)


# conformance scenario circular-requires of chain:requires-cycle
def test_circular_requires(tmp_path):
    got = _run(tmp_path, {
        "main.plain": "---\nrequires:\n  - first\n---\n" + MAIN,
        "first.plain": _mod("second", "first", "first"),
        "second.plain": _mod("first", "second", "second"),
    })
    exp = sorted([
        ("circular-requires", {"module": "second"}, {"file": "first.plain"}),
        ("circular-requires", {"module": "first"}, {"file": "second.plain"}),
    ], key=repr)
    assert got == exp, (exp, got)


# conformance scenario cycle-through-entry of chain:requires-cycle
def test_cycle_through_entry(tmp_path):
    got = _run(tmp_path, {
        "main.plain": "---\nrequires:\n  - mid\n---\n" + MAIN,
        "mid.plain": _mod("main", "middle", "middle"),
    })
    exp = sorted([
        ("circular-requires", {"module": "mid"}, {"file": "main.plain"}),
        ("circular-requires", {"module": "main"}, {"file": "mid.plain"}),
    ], key=repr)
    assert got == exp, (exp, got)
