# conformance tests of chain:link-collection
from plain_parser import read_project

IMPL = "- :Implementation: is built from this module alone.\n"
FS = "\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point{extra}.\n"


def main(fm="", impl_extra="", extra=""):
    return fm + "***implementation reqs***\n\n" + IMPL + impl_extra + FS.format(extra=extra)


def run(tmp_path, files):
    for n, t in files.items():
        (tmp_path / n).write_text(t)
    for n in ("a.md", "b.md", "c.md", "d.md", "notes.md", "alias.md"):
        if n not in files:
            (tmp_path / n).write_text("Notes.\n")
    return read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)


def got(res):
    return sorted(
        (f.name, tuple(sorted(f.fields.items())), tuple(sorted(f.about.items())))
        for f in res.findings
    )


def exp(items):
    return sorted(
        (n, (("target", t), ("text", x)), (("file", f),)) for n, x, t, f in items
    )


S = "same-link-text-for-two-files"
D = "same-file-under-two-link-texts"


# conformance scenario same-text-in-two-modules of chain:link-collection
def test_same_text_in_two_modules(tmp_path):
    res = run(tmp_path, {
        "main.plain": main("---\nrequires:\n  - base\n---\n", "- See [notes](b.md).\n"),
        "base.plain": "***implementation reqs***\n\n- :Implementation: follows the base rule.\n- See [notes](a.md).\n\n***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
    })
    assert [m["name"] for m in res.modules] == ["base", "main"], res.modules
    assert res.findings == [], res.findings


# conformance scenario text-to-second-target of chain:link-collection
def test_text_to_second_target(tmp_path):
    res = run(tmp_path, {"main.plain": main("", "- See [notes](a.md), then [notes](a.md) again.\n", ", see [notes](b.md)")})
    assert got(res) == exp([(S, "notes", "a.md", "main.plain"), (S, "notes", "b.md", "main.plain")]), res.findings


# conformance scenario target-under-second-text of chain:link-collection
def test_target_under_second_text(tmp_path):
    res = run(tmp_path, {"main.plain": main("", "- See [notes](a.md) and [design](a.md).\n", ", see [notes](b.md)")})
    assert got(res) == exp([
        (S, "notes", "a.md", "main.plain"), (S, "notes", "b.md", "main.plain"),
        (D, "notes", "a.md", "main.plain"), (D, "design", "a.md", "main.plain"),
    ]), res.findings


# conformance scenario targets-compared-as-written of chain:link-collection
def test_targets_compared_as_written(tmp_path):
    res = run(tmp_path, {"main.plain": main("", "- See [notes](notes.md).\n", ", see [notes](alias.md)")})
    assert got(res) == exp([(S, "notes", "notes.md", "main.plain"), (S, "notes", "alias.md", "main.plain")]), res.findings


# conformance scenario imported-item-counts of chain:link-collection
def test_imported_item_counts(tmp_path):
    res = run(tmp_path, {
        "main.plain": main("---\nimport:\n  - common\n---\n", "- See [notes](a.md).\n"),
        "common.plain": "***implementation reqs***\n\n- See [notes](b.md).\n",
    })
    assert got(res) == exp([(S, "notes", "b.md", "main.plain"), (S, "notes", "a.md", "main.plain")]), res.findings


BASE_EXP = """---
exported_concepts:
  - ":Note:"
---
***definitions***

- :Note: is {what}.

***implementation reqs***

- :Implementation: follows the base rule.

***functional specs***

# base-step
:Implementation: does the base step.
"""


# conformance scenario received-item-counts of chain:link-collection
def test_received_item_counts(tmp_path):
    res = run(tmp_path, {
        "main.plain": main("---\nrequires:\n  - base\n---\n", "- See [notes](b.md).\n"),
        "base.plain": BASE_EXP.format(what="[notes](a.md)"),
    })
    assert got(res) == exp([(S, "notes", "a.md", "main.plain"), (S, "notes", "b.md", "main.plain")]), res.findings


# conformance scenario both-modules-reported of chain:link-collection
def test_both_modules_reported(tmp_path):
    res = run(tmp_path, {
        "main.plain": main("---\nrequires:\n  - base\n---\n", "- See [guide](c.md) and [guide](d.md).\n"),
        "base.plain": "***implementation reqs***\n\n- :Implementation: follows the base rule.\n- See [notes](a.md) and [notes](b.md).\n\n***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
    })
    assert got(res) == exp([
        (S, "notes", "a.md", "base.plain"), (S, "notes", "b.md", "base.plain"),
        (S, "guide", "c.md", "main.plain"), (S, "guide", "d.md", "main.plain"),
    ]), res.findings


# acceptance scenario walk-fault-receives-nothing of chain:link-collection
def test_walk_fault_receives_nothing(tmp_path):
    res = run(tmp_path, {
        "main.plain": main("---\nrequires:\n  - mid\n---\n", "\n- :Implementation: keeps its [notes](b.md).\n"),
        "mid.plain": "---\nrequires:\n  - main\nexported_concepts:\n  - \":Note:\"\n---\n***definitions***\n\n- :Note: is kept in [notes](a.md).\n\n***implementation reqs***\n\n- :Implementation: follows the middle rule.\n\n***functional specs***\n\n# middle-step\n:Implementation: does the middle step.\n",
    })
    assert sorted((f.name, tuple(sorted(f.fields.items())), tuple(sorted(f.about.items()))) for f in res.findings) == [
        ("circular-requires", (("module", "main"),), (("file", "mid.plain"),)),
        ("circular-requires", (("module", "mid"),), (("file", "main.plain"),)),
    ], res.findings
