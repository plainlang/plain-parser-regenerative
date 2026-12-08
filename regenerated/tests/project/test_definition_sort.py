# conformance tests of concepts:definition-sort
from plain_parser import read_project

MAIN = (
    "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
    "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
)


def tail(who):
    return (
        f"***implementation reqs***\n\n- :Implementation: follows the {who} rule.\n\n"
        f"***functional specs***\n\n# {who}-step\n:Implementation: does the {who} step.\n"
    )


def run(tmp_path, files):
    for n, t in files.items():
        (tmp_path / n).write_text(t)
    return read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)


def defs(res, idx=-1):
    return [d["markdown"] for d in res.modules[idx]["tree"]["definitions"]]


# conformance scenario unrelated-definitions-keep-order of concepts:definition-sort
def test_unrelated_definitions_keep_order(tmp_path):
    res = run(tmp_path, {
        "main.plain": "---\nimport:\n  - middle\n---\n***definitions***\n\n"
        "- :Board: is a set of lanes.\n\n- :Task: is a unit of work.\n\n" + MAIN,
        "middle.plain": '---\nimport:\n  - shared\nrequired_concepts:\n  - ":Board:"\n---\n'
        "***implementation reqs***\n\n- :Implementation: handles each :Board:.\n",
        "shared.plain": '---\nrequired_concepts:\n  - ":Task:"\n---\n'
        "***implementation reqs***\n\n- :Implementation: handles each :Task:.\n",
    })
    assert res.modules[0]["name"] == "main"
    assert defs(res) == ["- :Board: is a set of lanes.", "- :Task: is a unit of work."]
    assert res.findings == [], res.findings


# conformance scenario later-round-in-release-order of concepts:definition-sort
def test_later_round_in_release_order(tmp_path):
    res = run(tmp_path, {
        "main.plain": "***definitions***\n\n- :Dock: moors a :Rack:.\n\n"
        "- :Board: is a set of lanes.\n\n- :Task: is a unit of work.\n\n"
        "- :Lane: holds each :Task:.\n\n- :Card: names a :Board:.\n\n"
        "- :Rack: leans on a :Board:.\n\n" + MAIN,
    })
    assert defs(res) == [
        "- :Board: is a set of lanes.",
        "- :Task: is a unit of work.",
        "- :Card: names a :Board:.",
        "- :Rack: leans on a :Board:.",
        "- :Lane: holds each :Task:.",
        "- :Dock: moors a :Rack:.",
    ], defs(res)
    assert res.findings == [], res.findings


# conformance scenario received-definition-sorted-with-own of concepts:definition-sort
def test_received_definition_sorted_with_own(tmp_path):
    res = run(tmp_path, {
        "main.plain": "---\nrequires:\n  - root\n---\n***definitions***\n\n"
        "- :Board: holds each :Task:.\n\n" + MAIN,
        "root.plain": '---\nexported_concepts:\n  - ":Task:"\n---\n'
        "***definitions***\n\n- :Task: is a unit of work.\n\n" + tail("root"),
    })
    assert [m["name"] for m in res.modules] == ["root", "main"]
    assert defs(res) == ["- :Task: is a unit of work.", "- :Board: holds each :Task:."], defs(res)
    assert res.findings == [], res.findings


# conformance scenario item-of-two-concepts-at-the-later of concepts:definition-sort
def test_item_of_two_concepts_at_the_later(tmp_path):
    res = run(tmp_path, {
        "main.plain": "***definitions***\n\n- :Wall: stands in a :Yard:.\n\n"
        "- :Vane: turns on a :Quay:.\n\n- :Xeno:, :Yard: are places.\n\n"
        "- :Quay: is a landing.\n\n" + MAIN,
    })
    assert defs(res) == [
        "- :Quay: is a landing.",
        "- :Xeno:, :Yard: are places.",
        "- :Wall: stands in a :Yard:.",
        "- :Vane: turns on a :Quay:.",
    ], defs(res)
    assert res.findings == [], res.findings


# conformance scenario forward-uses-in-reading-order of concepts:definition-sort
def test_forward_uses_in_reading_order(tmp_path):
    res = run(tmp_path, {
        "main.plain": "***definitions***\n\n- :Board: holds a :Task:, a :Card: and a :Lane:.\n\n"
        "- :Lane: is a column.\n\n- :Card: is a note.\n\n- :Task: is a unit of work.\n\n" + MAIN,
    })
    assert defs(res) == [
        "- :Task: is a unit of work.",
        "- :Card: is a note.",
        "- :Lane: is a column.",
        "- :Board: holds a :Task:, a :Card: and a :Lane:.",
    ], defs(res)
    assert res.findings == [], res.findings
