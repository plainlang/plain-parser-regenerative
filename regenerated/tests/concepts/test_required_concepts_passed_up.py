# conformance tests of concepts:required-concepts-passed-up
from plain_parser import read_project

BODY = (
    "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
    "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
)


def run(tmp_path, files):
    for n, t in files.items():
        (tmp_path / n).write_text(t)
    res = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)
    return [(f.name, f.fields, f.about) for f in res.findings]


EXP = [("required-concept-not-defined", {"concepts": [":Task:"]}, {"file": "main.plain"})]


# conformance scenario required-concept-passed-up of concepts:required-concepts-passed-up
def test_passed_up(tmp_path):
    got = run(tmp_path, {
        "main.plain": "---\nimport:\n  - middle\n---\n***definitions***\n\n- :Board: is a set of tasks.\n\n" + BODY,
        "middle.plain": "---\nimport:\n  - shared\nrequired_concepts:\n  - \":Board:\"\n---\n"
        "***implementation reqs***\n\n- :Implementation: handles each :Board:.\n",
        "shared.plain": "---\nrequired_concepts:\n  - :Task:\n---\n"
        "***implementation reqs***\n\n- :Implementation: handles each :Task:.\n",
    })
    assert got == EXP, (EXP, got)


# conformance scenario required-concept-passed-up-without-key of concepts:required-concepts-passed-up
def test_passed_up_without_key(tmp_path):
    got = run(tmp_path, {
        "main.plain": "---\nimport:\n  - middle\n---\n" + BODY,
        "middle.plain": "---\nimport:\n  - shared\n---\n"
        "***implementation reqs***\n\n- :Implementation: follows the middle rule.\n",
        "shared.plain": "---\nrequired_concepts:\n  - :Task:\n---\n"
        "***implementation reqs***\n\n- :Implementation: handles each :Task:.\n",
    })
    assert got == EXP, (EXP, got)
