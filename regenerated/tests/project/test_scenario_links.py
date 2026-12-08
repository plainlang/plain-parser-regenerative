# conformance tests of project:scenario-links
from plain_parser import read_project

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""

HEADER = "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n"


def tf(body):
    return HEADER + body + "\n***acceptance tests***\n"


def run(tmp_path, files):
    for name, text in files.items():
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    dirs = [str(tmp_path)]
    res = read_project(str(tmp_path / "main.plain"), dirs, [str(tmp_path / "tests")], False, False)
    return res, dirs


def finds(res):
    return sorted(((f.name, f.fields, f.about) for f in res.findings), key=repr)


TF = "tests/main/entry-point.plain"
TEST_FILES = [{"name": TF, "module": "main", "func_id": "entry-point"}]


# conformance scenario scenario-link-in-resource-map of project:scenario-links
def test_scenario_link_in_resource_map(tmp_path):
    res, _ = run(
        tmp_path,
        {
            "main.plain": WF,
            "notes.md": "Notes.\n",
            TF: tf("# runs\nIt reads [the notes](notes.md).\n"),
        },
    )
    assert res.findings == [], res.findings
    fs = res.modules[0]["tree"]["functional specs"][0]
    assert res.modules[0]["name"] == "main"
    assert fs["id"] == "entry-point", fs
    assert fs["conformance_tests"] == [
        {
            "id": "runs",
            "text": "It reads `[resource]the notes`.",
            "linked_resources": [{"text": "the notes", "target": "notes.md"}],
        }
    ], fs["conformance_tests"]
    assert res.test_files == TEST_FILES, res.test_files
    assert res.resources == {"notes.md": {"path": "notes.md"}}, res.resources


# conformance scenario one-file-from-three-places of project:scenario-links
def test_one_file_from_three_places(tmp_path):
    main = """***definitions***

- :Task: is described in [the notes](notes.md).

***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point that runs each :Task:, see [the notes](notes.md).
"""
    res, _ = run(
        tmp_path,
        {
            "main.plain": main,
            "notes.md": "Notes.\n",
            TF: tf("# runs\nIt reads [the notes](notes.md).\n"),
        },
    )
    assert res.findings == [], res.findings
    assert [m["name"] for m in res.modules] == ["main"], res.modules
    assert res.test_files == TEST_FILES, res.test_files
    assert res.resources == {"notes.md": {"path": "notes.md"}}, res.resources


# conformance scenario missing-scenario-link of project:scenario-links
def test_missing_scenario_link(tmp_path):
    res, dirs = run(
        tmp_path,
        {
            "main.plain": WF,
            "tests/main/notes.md": "Notes.\n",
            "notes2.md": "Notes.\n",
            TF: tf("# runs\nIt reads [the notes](notes.md).\n\n# odd\nIt reads [a`b](notes2.md).\n"),
        },
    )
    exp = sorted(
        [
            (
                "link-target-not-found",
                {"target": "notes.md", "directories": dirs, "file": TF, "scenario_id": "runs"},
                {"file": TF, "section": "conformance tests", "scenario_id": "runs"},
            ),
            (
                "link-text-empty-or-not-plain",
                {"target": "notes2.md", "file": TF, "scenario_id": "odd"},
                {"file": TF, "section": "conformance tests", "scenario_id": "odd"},
            ),
        ],
        key=repr,
    )
    assert finds(res) == exp, (finds(res), exp)


MAIN_LINK = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point, see [the notes](notes.md).
"""


# conformance scenario scenario-text-for-another-target of project:scenario-links
def test_scenario_text_for_another_target(tmp_path):
    res, _ = run(
        tmp_path,
        {
            "main.plain": MAIN_LINK,
            "notes.md": "Notes.\n",
            "other.md": "Other notes.\n",
            TF: tf("# runs\nIt reads [the notes](other.md).\n"),
        },
    )
    about = {"file": "main.plain"}
    exp = sorted(
        [
            ("same-link-text-for-two-files", {"text": "the notes", "target": "notes.md"}, about),
            ("same-link-text-for-two-files", {"text": "the notes", "target": "other.md"}, about),
        ],
        key=repr,
    )
    assert finds(res) == exp, (finds(res), exp)


# conformance scenario scenario-target-under-second-text of project:scenario-links
def test_scenario_target_under_second_text(tmp_path):
    res, _ = run(
        tmp_path,
        {
            "main.plain": MAIN_LINK,
            "notes.md": "Notes.\n",
            TF: tf("# runs\nIt reads [the other notes](notes.md).\n"),
        },
    )
    about = {"file": "main.plain"}
    exp = sorted(
        [
            ("same-file-under-two-link-texts", {"text": "the notes", "target": "notes.md"}, about),
            ("same-file-under-two-link-texts", {"text": "the other notes", "target": "notes.md"}, about),
        ],
        key=repr,
    )
    assert finds(res) == exp, (finds(res), exp)
