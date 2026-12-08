# conformance tests of concepts:definition-cycles
from plain_parser import read_project

TAIL = (
    "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
    "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
)


def _run(tmp_path, text):
    text = text.replace("<", ":").replace(">", ":")
    (tmp_path / "main.plain").write_text(text)
    return read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)


def _finds(res):
    return sorted(
        ((f.name, f.fields, f.about) for f in res.findings), key=repr
    )


def _cyc(cycles):
    return (
        "circular-definitions",
        {"count": 1, "cycles": cycles},
        {"file": "main.plain"},
    )


# conformance scenario self-use-is-no-cycle of concepts:definition-cycles
def test_self_use_is_no_cycle(tmp_path):
    res = _run(
        tmp_path,
        "***definitions***\n\n- <Task> is a unit of work that may hold another <Task>.\n\n" + TAIL,
    )
    assert res.findings == [], res.findings
    assert [m["name"] for m in res.modules] == ["main"], res.modules


# conformance scenario concepts-defined-together-no-cycle of concepts:definition-cycles
def test_concepts_defined_together_no_cycle(tmp_path):
    res = _run(
        tmp_path,
        "***definitions***\n\n- <Xeno>, <Yard> are places, each <Yard> beside a <Xeno>.\n\n" + TAIL,
    )
    assert res.findings == [], res.findings
    assert [m["name"] for m in res.modules] == ["main"], res.modules


# conformance scenario two-concept-cycle of concepts:definition-cycles
def test_two_concept_cycle(tmp_path):
    res = _run(
        tmp_path,
        "***definitions***\n\n- <Note> is a remark.\n\n- <Task> sits on a <Board>.\n\n"
        "- <Board> holds each <Task>.\n\n" + TAIL,
    )
    assert _finds(res) == [_cyc([":Task: -> :Board: -> :Task:"])], res.findings


# conformance scenario concept-defined-together-on-cycle of concepts:definition-cycles
def test_concept_defined_together_on_cycle(tmp_path):
    res = _run(
        tmp_path,
        "***definitions***\n\n- <Xeno>, <Yard> are places near a <Zed>.\n\n"
        "- <Zed> is the end of a <Yard>.\n\n" + TAIL,
    )
    assert _finds(res) == [_cyc([":Yard: -> :Zed: -> :Yard:"])], res.findings


# conformance scenario cycle-from-earliest-defined-not-first-used of concepts:definition-cycles
def test_cycle_from_earliest_defined(tmp_path):
    res = _run(
        tmp_path,
        "***definitions***\n\n- <Note> is a remark on a <Lane>.\n\n- <Board> holds each <Lane>.\n\n"
        "- <Lane> is a column of a <Board>.\n\n" + TAIL,
    )
    assert _finds(res) == [_cyc([":Board: -> :Lane: -> :Board:"])], res.findings


# conformance scenario undefined-and-cycle of concepts:definition-cycles
def test_undefined_and_cycle(tmp_path):
    res = _run(
        tmp_path,
        "***definitions***\n\n- <Task> is on a <Board>.\n\n- <Board> holds a <Task> and a <Lane>.\n\n" + TAIL,
    )
    exp = [
        (
            "undefined-concept",
            {
                "concept": ":Lane:",
                "markdown": "- :Board: holds a :Task: and a :Lane:.",
                "chain_modules": ["main"],
            },
            {"file": "main.plain", "section": "definitions", "item": 2},
        ),
        _cyc([":Task: -> :Board: -> :Task:"]),
    ]
    assert _finds(res) == sorted(exp, key=repr), res.findings


# acceptance scenario duplicate-hides-cycle of concepts:definition-cycles
def test_duplicate_hides_cycle(tmp_path):
    res = _run(
        tmp_path,
        "***definitions***\n\n- <Task> is on a <Board>.\n\n- <Board> holds a <Task>.\n\n"
        "- <Task> is a unit.\n\n" + TAIL,
    )
    exp = [("concept-defined-twice", {"concepts": [":Task:"]}, {"file": "main.plain"})]
    assert _finds(res) == exp, res.findings


# acceptance scenario valid-name-beside-invalid of concepts:definition-cycles
def test_valid_name_beside_invalid(tmp_path):
    res = _run(
        tmp_path,
        "***definitions***\n\n- <Task>, :bad*name: are units of work on a <Board>.\n\n"
        "- <Board> holds each <Task>.\n\n"
        "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
        "- :Implementation: handles each <Task>.\n\n"
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
    )
    exp = [
        (
            "invalid-concept-name",
            {"candidate": ":bad*name:"},
            {"file": "main.plain", "section": "definitions", "item": 1},
        )
    ]
    assert _finds(res) == exp, res.findings
