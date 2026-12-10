"""Conformance tests of the functionality link-collection."""

NOTES = "Notes.\n"
FILES = {name: NOTES for name in ("a.md", "b.md", "c.md", "d.md", "notes.md", "alias.md")}


def plain(items, entry="", front=""):
    return (
        front
        + "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n"
        + "".join(f"- {item}\n" for item in items)
        + "\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point"
        + entry
        + ".\n"
    )


def base(items, step="base", exports=None, definition=None):
    front = f'---\nexported_concepts:\n  - "{exports}"\n---\n' if exports else ""
    defs = f"***definitions***\n\n- {definition}\n\n" if definition else ""
    return (
        front
        + defs
        + "***implementation reqs***\n\n- :Implementation: follows the base rule.\n"
        + "".join(f"- {item}\n" for item in items)
        + f"\n***functional specs***\n\n# {step}-step\n:Implementation: does the {step} step.\n"
    )


def conflict(kind, text, target, file="main.plain"):
    return {
        "name": kind,
        "fields": {"text": text, "target": target},
        "about": {"file": file},
    }


TEXT = "same-link-text-for-two-files"
FILE = "same-file-under-two-link-texts"


def test_same_text_in_two_modules(scenario):
    scenario.write_all(FILES)
    scenario.write("main.plain", plain(["See [notes](b.md)."], front="---\nrequires:\n  - base\n---\n"))
    scenario.write("base.plain", base(["See [notes](a.md)."]))
    result = scenario.project("main.plain")
    scenario.check_result(result, {"modules": [{"name": "base"}, {"name": "main"}], "findings": []})


def test_text_to_second_target(scenario):
    scenario.write_all(FILES)
    scenario.write(
        "main.plain", plain(["See [notes](a.md), then [notes](a.md) again."], entry=", see [notes](b.md)")
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding(TEXT, {"text": "notes", "target": "a.md"}),
            scenario.finding(TEXT, {"text": "notes", "target": "b.md"}),
        ],
    )


def test_target_under_second_text(scenario):
    scenario.write_all(FILES)
    scenario.write("main.plain", plain(["See [notes](a.md) and [design](a.md)."], entry=", see [notes](b.md)"))
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding(TEXT, {"text": "notes", "target": "a.md"}),
            scenario.finding(TEXT, {"text": "notes", "target": "b.md"}),
            scenario.finding(FILE, {"text": "notes", "target": "a.md"}),
            scenario.finding(FILE, {"text": "design", "target": "a.md"}),
        ],
    )


def test_targets_compared_as_written(scenario):
    scenario.write_all(FILES)
    scenario.write("main.plain", plain(["See [notes](notes.md)."], entry=", see [notes](alias.md)"))
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding(TEXT, {"text": "notes", "target": "notes.md"}),
            scenario.finding(TEXT, {"text": "notes", "target": "alias.md"}),
        ],
    )


def test_imported_item_counts(scenario):
    scenario.write_all(FILES)
    scenario.write("main.plain", plain(["See [notes](a.md)."], front="---\nimport:\n  - common\n---\n"))
    scenario.write("common.plain", "***implementation reqs***\n\n- See [notes](b.md).\n")
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding(TEXT, {"text": "notes", "target": "b.md"}),
            scenario.finding(TEXT, {"text": "notes", "target": "a.md"}),
        ],
    )


def test_received_item_counts(scenario):
    scenario.write_all(FILES)
    scenario.write("main.plain", plain(["See [notes](b.md)."], front="---\nrequires:\n  - base\n---\n"))
    scenario.write("base.plain", base([], exports="<Note>", definition="<Note> is [notes](a.md)."))
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding(TEXT, {"text": "notes", "target": "a.md"}),
            scenario.finding(TEXT, {"text": "notes", "target": "b.md"}),
        ],
    )


def test_both_modules_reported(scenario):
    scenario.write_all(FILES)
    scenario.write("main.plain", plain(["See [guide](c.md) and [guide](d.md)."], front="---\nrequires:\n  - base\n---\n"))
    scenario.write("base.plain", base(["See [notes](a.md) and [notes](b.md)."]))
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding(TEXT, {"text": "notes", "target": "a.md"}, file="base.plain"),
            scenario.finding(TEXT, {"text": "notes", "target": "b.md"}, file="base.plain"),
            scenario.finding(TEXT, {"text": "guide", "target": "c.md"}),
            scenario.finding(TEXT, {"text": "guide", "target": "d.md"}),
        ],
    )


def test_walk_fault_receives_nothing(scenario):
    scenario.write_all(FILES)
    scenario.write(
        "main.plain",
        "---\nrequires:\n  - mid\n---\n***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
        "- :Implementation: keeps its [notes](b.md).\n\n"
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
    )
    scenario.write(
        "mid.plain",
        '---\nrequires:\n  - main\nexported_concepts:\n  - "<Note>"\n---\n'
        "***definitions***\n\n- <Note> is kept in [notes](a.md).\n\n"
        "***implementation reqs***\n\n- :Implementation: follows the middle rule.\n\n"
        "***functional specs***\n\n# middle-step\n:Implementation: does the middle step.\n",
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding("circular-requires", {"module": "mid"}),
            scenario.finding("circular-requires", {"module": "main"}, file="mid.plain"),
        ],
    )
