# conformance tests of concepts:required-concepts-through-requires
from plain_parser import read_project

BODY = (
    "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
    "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
)
BASE_TAIL = (
    "***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
    "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n"
)


def run(tmp_path, files):
    for n, t in files.items():
        (tmp_path / n).write_text(t)
    return read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)


# conformance scenario required-module-own-required-concepts of concepts:required-concepts-through-requires
def test_required_module_own_required_concepts(tmp_path):
    res = run(tmp_path, {
        "main.plain": "---\nrequires:\n  - base\n---\n" + BODY,
        "base.plain": '---\nrequired_concepts:\n  - ":Board:"\n---\n' + BASE_TAIL,
    })
    names = [m["name"] for m in res.modules]
    assert names == ["base", "main"], names
    assert res.findings == [], res.findings


# conformance scenario required-concept-not-received of concepts:required-concepts-through-requires
def test_required_concept_not_received(tmp_path):
    res = run(tmp_path, {
        "main.plain": "---\nrequires:\n  - base\nimport:\n  - shared\n---\n" + BODY,
        "base.plain": '---\nexported_concepts:\n  - ":Task:"\n---\n***definitions***\n\n'
        "- :Task: is a unit of work.\n\n" + BASE_TAIL,
        "shared.plain": "---\nrequired_concepts:\n  - :Task:\n---\n"
        "***implementation reqs***\n\n- :Implementation: handles each :Task:.\n",
    })
    got = [(f.name, f.fields, f.about) for f in res.findings]
    exp = [("required-concept-not-defined", {"concepts": [":Task:"]}, {"file": "main.plain"})]
    assert got == exp, (exp, got)
