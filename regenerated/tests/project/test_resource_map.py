# conformance tests of project:resource-map
from plain_parser import read_project

IMPL = "***implementation reqs***\n\n- :Implementation: "
FS = "\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point"


def _run(tmp_path, files):
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    return read_project(
        str(tmp_path / "main.plain"),
        [str(tmp_path)],
        [str(tmp_path / "tests")],
        False,
        False,
    )


def _check(res, names, resources):
    assert res.findings == [], res.findings
    assert [m["name"] for m in res.modules] == names, res.modules
    assert res.test_files == [], res.test_files
    assert res.resources == {k: {"path": v} for k, v in resources.items()}, res.resources


# conformance scenario imported-item-link of project:resource-map
def test_imported_item_link(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nimport:\n  - common\n---\n"
            + IMPL
            + "is built from this module alone, see [notes](notes.md).\n"
            + FS
            + ", see [notes](notes.md).\n",
            "common.plain": IMPL + "follows the common rule, see [notes](notes.md).\n",
            "notes.md": "Notes.\n",
        },
    )
    _check(res, ["main"], {"notes.md": "notes.md"})


# conformance scenario targets-of-every-module of project:resource-map
def test_targets_of_every_module(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nrequires:\n  - base\n---\n"
            + IMPL
            + "is built from this module alone, see [beta](b.md) and [alpha](a.md).\n"
            + FS
            + ".\n",
            "base.plain": IMPL
            + "follows the base rule, see [zeta](z.md).\n"
            + "\n***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
            "a.md": "A.\n",
            "b.md": "B.\n",
            "z.md": "Z.\n",
        },
    )
    _check(res, ["base", "main"], {"z.md": "z.md", "b.md": "b.md", "a.md": "a.md"})
    assert list(res.resources) == ["z.md", "b.md", "a.md"], list(res.resources)


# conformance scenario linked-in-two-modules of project:resource-map
def test_linked_in_two_modules(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nrequires:\n  - base\n---\n"
            + IMPL
            + "is built from this module alone, see [apple](a.md) and [notes](notes.md).\n"
            + FS
            + ".\n",
            "base.plain": IMPL
            + "follows the base rule, see [notes](notes.md).\n"
            + "\n***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
            "a.md": "A.\n",
            "notes.md": "Notes.\n",
        },
    )
    _check(res, ["base", "main"], {"notes.md": "notes.md", "a.md": "a.md"})
