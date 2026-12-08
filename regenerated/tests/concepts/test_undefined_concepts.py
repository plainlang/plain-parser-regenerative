# conformance tests of concepts:undefined-concepts
from plain_parser import read_project

IMPL = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
FS = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def tail(who):
    return (
        f"***implementation reqs***\n\n- :Implementation: follows the {who} rule.\n\n"
        f"***functional specs***\n\n# {who}-step\n:Implementation: does the {who} step.\n"
    )


def run(tmp_path, files):
    for n, t in files.items():
        (tmp_path / n).write_text(t)
    return read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)


def got(res):
    return sorted(
        ((f.name, f.fields, f.about) for f in res.findings), key=repr
    )


def und(concept, md, mods, file, section, **loc):
    return (
        "undefined-concept",
        {"concept": concept, "markdown": md, "chain_modules": mods},
        {"file": file, "section": section, **loc},
    )


# conformance scenario imported-item-uses-own-definition of concepts:undefined-concepts
def test_imported_item_uses_own_definition(tmp_path):
    res = run(tmp_path, {
        "main.plain": "---\nimport:\n  - lib\n---\n***definitions***\n\n"
        "- :Task: is a unit of work.\n\n" + IMPL + FS,
        "lib.plain": "***implementation reqs***\n\n- :Implementation: handles each :Task:.\n",
    })
    assert res.findings == [], res.findings
    assert [m["name"] for m in res.modules] == ["main"], res.modules


# conformance scenario names-no-concept of concepts:undefined-concepts
def test_names_no_concept(tmp_path):
    res = run(tmp_path, {
        "main.plain": '{% assign c = ":" %}\n' + IMPL + "***functional specs***\n\n# entry-point\n"
        ":Implementation: ends each line with <br> at 10{{ c }}30{{ c }}45.\n",
    })
    assert res.findings == [], res.findings
    assert [m["name"] for m in res.modules] == ["main"], res.modules


# conformance scenario undefined-in-functionality of concepts:undefined-concepts
def test_undefined_in_functionality(tmp_path):
    res = run(tmp_path, {
        "main.plain": IMPL + "***functional specs***\n\n# entry-point\n"
        ":Implementation: has an entry point on a :Shelf:.\n",
    })
    want = [und(":Shelf:", ":Implementation: has an entry point on a :Shelf:.", ["main"],
                "main.plain", "functional specs", func_id="entry-point")]
    assert got(res) == want, (want, got(res))


# conformance scenario concept-used-twice-in-item of concepts:undefined-concepts
def test_concept_used_twice_in_item(tmp_path):
    res = run(tmp_path, {
        "main.plain": IMPL + "- :Implementation: has a :Lane: beside each :Lane:.\n\n" + FS,
    })
    e = und(":Lane:", "- :Implementation: has a :Lane: beside each :Lane:.", ["main"],
            "main.plain", "implementation reqs", item=2)
    assert got(res) == [e, e], got(res)


# conformance scenario unlisted-ancestor-export-undefined of concepts:undefined-concepts
def test_unlisted_ancestor_export_undefined(tmp_path):
    res = run(tmp_path, {
        "main.plain": "---\nrequires:\n  - middle\n---\n" + IMPL
        + "***functional specs***\n\n# entry-point\n:Implementation: has an entry point and a :Beta:.\n",
        "middle.plain": "---\nrequires:\n  - root\n---\n" + tail("middle"),
        "root.plain": '---\nexported_concepts:\n  - ":Beta:"\n---\n***definitions***\n\n'
        "- :Alpha: is the first letter.\n\n- :Beta: follows :Alpha:.\n\n" + tail("root"),
    })
    want = [
        und(":Beta:", ":Implementation: has an entry point and a :Beta:.", ["main"],
            "main.plain", "functional specs", func_id="entry-point"),
        und(":Alpha:", "- :Beta: follows :Alpha:.", ["middle"], "root.plain", "definitions", item=2),
    ]
    assert got(res) == sorted(want, key=repr), (want, got(res))


# conformance scenario independent-faults of concepts:undefined-concepts
def test_independent_faults(tmp_path):
    res = run(tmp_path, {
        "main.plain": "---\nrequires:\n  - base\n---\n***definitions***\n\n"
        "- A board is a set of lanes.\n\n- :Task: sits on a :Board:.\n\n- :Task: is a job.\n\n"
        "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
        "- :Implementation: puts each :Task: in a :Lane:.\n\n"
        "***test reqs***\n\n- :ConformanceTests: use a :Shelf:.\n\n"
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point and a :Card:.\n",
        "base.plain": "***implementation reqs***\n\n- :Implementation: follows the base rule on a :Mesh:.\n\n"
        "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
    })
    want = [
        ("definition-not-starting-with-concept", {"markdown": "- A board is a set of lanes."},
         {"file": "main.plain", "section": "definitions", "item": 1}),
        ("concept-defined-twice", {"concepts": [":Task:"]}, {"file": "main.plain"}),
        und(":Board:", "- :Task: sits on a :Board:.", ["main"], "main.plain", "definitions", item=2),
        und(":Lane:", "- :Implementation: puts each :Task: in a :Lane:.", ["main"],
            "main.plain", "implementation reqs", item=2),
        und(":Shelf:", "- :ConformanceTests: use a :Shelf:.", ["main"], "main.plain", "test reqs", item=1),
        und(":Card:", ":Implementation: has an entry point and a :Card:.", ["main"],
            "main.plain", "functional specs", func_id="entry-point"),
        und(":Mesh:", "- :Implementation: follows the base rule on a :Mesh:.", ["base"],
            "base.plain", "implementation reqs", item=1),
    ]
    assert got(res) == sorted(want, key=repr), (want, got(res))
