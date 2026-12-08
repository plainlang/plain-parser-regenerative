# conformance tests of project:link-location
import os

from plain_parser import read_project

HEAD = """***implementation reqs***

- :Implementation: is built from this module alone.
"""
TAIL = """
***functional specs***

# entry-point
:Implementation: has an entry point.
"""


def mod(link_line):
    return HEAD + link_line + "\n" + TAIL


def run(tmp_path, files, main="main.plain", dirs=None, tests=(), load=False, links=()):
    for name, text in files.items():
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    for x, y in links:
        os.symlink(tmp_path / y, tmp_path / x)
    if dirs is None:
        dirs = [tmp_path]
        if (tmp_path / "templates").exists():
            dirs.append(tmp_path / "templates")
    return read_project(
        str(tmp_path / main), [str(d) for d in dirs], [str(t) for t in tests], False, load
    ), [str(d) for d in dirs]


def finds(res):
    return sorted(((f.name, f.fields, f.about) for f in res.findings), key=repr)


IMPL = {"file": "main.plain", "section": "implementation reqs", "item": 2}


# conformance scenario directory-does-not-hide-file of project:link-location
def test_directory_does_not_hide_file(tmp_path):
    res, _ = run(
        tmp_path,
        {
            "main.plain": mod("- See [notes](notes)."),
            "notes/readme.md": "Readme.\n",
            "templates/notes": "Notes.\n",
        },
        tests=[tmp_path / "tests"],
    )
    assert [m["name"] for m in res.modules] == ["main"], res.modules
    assert res.test_files == [], res.test_files
    assert res.resources == {"notes": {"path": "templates/notes"}}, res.resources
    assert res.findings == [], res.findings


# conformance scenario target-is-folder of project:link-location
def test_target_is_folder(tmp_path):
    res, dirs = run(
        tmp_path,
        {
            "main.plain": mod("- See [docs](docs) and [here](.)."),
            "docs/readme.md": "Readme.\n",
            "templates/docs/readme.md": "Readme.\n",
        },
    )
    exp = sorted(
        [
            ("link-target-is-folder", {"target": "docs", "path": os.path.realpath(tmp_path / "docs")}, IMPL),
            ("link-target-is-folder", {"target": ".", "path": os.path.realpath(tmp_path)}, IMPL),
        ],
        key=repr,
    )
    assert finds(res) == exp, (finds(res), exp)


# conformance scenario target-outside-by-parent-segment of project:link-location
def test_outside_by_parent_segment(tmp_path):
    res, _ = run(
        tmp_path,
        {
            "project/main.plain": mod("- See [notes](../shared/notes.md)."),
            "shared/notes.md": "Notes.\n",
        },
        main="project/main.plain",
        dirs=[tmp_path / "project"],
    )
    exp = [
        (
            "link-target-outside-project-folders",
            {"target": "../shared/notes.md", "path": os.path.realpath(tmp_path / "shared/notes.md")},
            IMPL,
        )
    ]
    assert finds(res) == exp, (finds(res), exp)


# conformance scenario target-outside-by-symlink of project:link-location
def test_outside_by_symlink(tmp_path):
    (tmp_path / "project").mkdir()
    res, _ = run(
        tmp_path,
        {
            "project/main.plain": mod("- See [notes](notes.md)."),
            "shared/notes.md": "Notes.\n",
        },
        main="project/main.plain",
        dirs=[tmp_path / "project"],
        links=[("project/notes.md", "shared/notes.md")],
    )
    exp = [
        (
            "link-target-outside-project-folders",
            {"target": "notes.md", "path": os.path.realpath(tmp_path / "shared/notes.md")},
            IMPL,
        )
    ]
    assert finds(res) == exp, (finds(res), exp)


# conformance scenario parent-segment-from-template-dir-outside of project:link-location
def test_parent_segment_from_template_dir_outside(tmp_path):
    res, _ = run(
        tmp_path,
        {
            "app/main.plain": mod("- See [notes](../notes.md)."),
            "tpl/notes.md": "Notes.\n",
            "tpl/sub/readme.md": "Readme.\n",
        },
        main="app/main.plain",
        dirs=[tmp_path / "app", tmp_path / "tpl/sub"],
    )
    exp = [
        (
            "link-target-outside-project-folders",
            {"target": "../notes.md", "path": os.path.realpath(tmp_path / "tpl/notes.md")},
            IMPL,
        )
    ]
    assert finds(res) == exp, (finds(res), exp)


# conformance scenario every-missing-link of project:link-location
def test_every_missing_link(tmp_path):
    res, dirs = run(
        tmp_path,
        {
            "main.plain": "---\nimport:\n  - lib/shared\nrequires:\n  - base\n---\n"
            "***implementation reqs***\n\n"
            "- :Implementation: is built from this module alone, see [gone](gone.md) and [gone](gone.md).\n\n"
            "***functional specs***\n\n# entry-point\n"
            ":Implementation: has an entry point, see [gone](gone.md).\n",
            "base.plain": "---\nimport:\n  - lib/shared\n---\n"
            "***implementation reqs***\n\n- :Implementation: follows the base rule, see [gone](gone.md).\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
            "lib/shared.plain": "***implementation reqs***\n\n"
            "- :Implementation: follows the shared rule, see [gone](gone.md).\n",
        },
    )
    fields = {"target": "gone.md", "directories": dirs}

    def about(file):
        return {"file": file, "section": "implementation reqs", "item": 1}

    exp = [
        ("link-target-not-found", fields, about("main.plain")),
        ("link-target-not-found", fields, about("main.plain")),
        (
            "link-target-not-found",
            fields,
            {"file": "main.plain", "section": "functional specs", "func_id": "entry-point"},
        ),
        ("link-target-not-found", fields, about("base.plain")),
        ("link-target-not-found", fields, about("lib/shared.plain")),
    ]
    assert finds(res) == sorted(exp, key=repr), (finds(res), exp)


# acceptance scenario shape-fault-before-location of project:link-location
def test_shape_fault_before_location(tmp_path):
    res, dirs = run(
        tmp_path,
        {"main.plain": mod("- See [x](https://example.com/x.md) and [](gone.md).")},
        load=True,
    )
    exp = [
        ("link-not-relative", {"text": "x", "target": "https://example.com/x.md"}, IMPL),
        ("link-text-empty-or-not-plain", {"target": "gone.md"}, IMPL),
        ("link-target-not-found", {"target": "gone.md", "directories": dirs}, IMPL),
    ]
    assert finds(res) == sorted(exp, key=repr), (finds(res), exp)
