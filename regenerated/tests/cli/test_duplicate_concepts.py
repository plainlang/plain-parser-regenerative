# conformance tests of concepts:duplicate-concepts
from plain_parser import read_project

TAIL = (
    "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
    "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
)


def _run(tmp_path, files):
    for n, t in files.items():
        (tmp_path / n).write_text(t)
    res = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)
    return [(f.name, f.fields, f.about) for f in res.findings]


def _exp(concepts):
    return [("concept-defined-twice", {"concepts": concepts}, {"file": "main.plain"})]


# conformance scenario concept-defined-three-times of concepts:duplicate-concepts
def test_concept_defined_three_times(tmp_path):
    d = "***definitions***\n\n- :Task: is a unit of work.\n\n- :Task: is a piece of work.\n\n- :Task: is a job.\n\n"
    got = _run(tmp_path, {"main.plain": d + TAIL})
    assert got == _exp([":Task:"]), got


# conformance scenario predefined-concept-defined of concepts:duplicate-concepts
def test_predefined_concept_defined(tmp_path):
    d = "***definitions***\n\n- :Implementation: is the code.\n\n"
    got = _run(tmp_path, {"main.plain": d + TAIL})
    assert got == _exp([":Implementation:"]), got


# conformance scenario imported-concept-defined-again of concepts:duplicate-concepts
def test_imported_concept_defined_again(tmp_path):
    main = "---\nimport:\n  - lib\n---\n***definitions***\n\n- :Task: is a piece of work.\n\n" + TAIL
    lib = (
        "***definitions***\n\n- :Task: is a unit of work.\n\n"
        "***implementation reqs***\n\n- :Implementation: follows the lib rule.\n"
    )
    got = _run(tmp_path, {"main.plain": main, "lib.plain": lib})
    assert got == _exp([":Task:"]), got


# conformance scenario received-concept-defined-again of concepts:duplicate-concepts
def test_received_concept_defined_again(tmp_path):
    main = "---\nrequires:\n  - root\n---\n***definitions***\n\n- :Task: is a piece of work.\n\n" + TAIL
    root = (
        '---\nexported_concepts:\n  - ":Task:"\n---\n***definitions***\n\n- :Task: is a unit of work.\n\n'
        "***implementation reqs***\n\n- :Implementation: follows the root rule.\n\n"
        "***functional specs***\n\n# root-step\n:Implementation: does the root step.\n"
    )
    got = _run(tmp_path, {"main.plain": main, "root.plain": root})
    assert got == _exp([":Task:"]), got


# conformance scenario duplicates-in-first-definition-order of concepts:duplicate-concepts
def test_duplicates_in_first_definition_order(tmp_path):
    d = (
        "***definitions***\n\n- :Task: is a unit of work.\n\n- :Board: is a set of tasks.\n\n"
        "- :Card: is a note.\n\n- :Card: is a card.\n\n- :Board: is a board.\n\n- :Task: is a task.\n\n"
    )
    got = _run(tmp_path, {"main.plain": d + TAIL})
    assert got == _exp([":Task:", ":Board:", ":Card:"]), got
