# conformance tests of concepts:required-concepts
from plain_parser import read_project

BODY = (
    "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
    "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
)


def fm(**keys):
    out = "---\n"
    for k, v in keys.items():
        out += k + ":\n" + "".join(f'  - "{x}"\n' for x in v)
    return out + "---\n"


def run(tmp_path, files):
    for n, t in files.items():
        (tmp_path / n).write_text(t)
    return read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)


def req(name, extra=""):
    return fm(required_concepts=[":Task:"]) + f"***implementation reqs***\n\n- :Implementation: {extra}\n"


def finds(res):
    return sorted(((f.name, f.fields, f.about) for f in res.findings), key=repr)


# conformance scenario required-concept-defined-by-import of concepts:required-concepts
def test_defined_by_import(tmp_path):
    res = run(tmp_path, {
        "main.plain": fm(**{"import": ["shared", "glossary"]}) + BODY,
        "shared.plain": req("s", "handles each :Task:."),
        "glossary.plain": "***definitions***\n\n- :Task: is a unit of work.\n\n***implementation reqs***\n\n- :Implementation: follows the glossary rule.\n",
    })
    assert finds(res) == [], finds(res)
    m = res.modules
    assert len(m) == 1 and m[0]["name"] == "main"
    assert m[0]["tree"]["definitions"] == [{"markdown": "- :Task: is a unit of work."}], m


# conformance scenario own-required-concepts-not-checked of concepts:required-concepts
def test_own_not_checked(tmp_path):
    res = run(tmp_path, {"main.plain": fm(required_concepts=[":Board:"]) + BODY})
    assert finds(res) == [], finds(res)
    assert [x["name"] for x in res.modules] == ["main"], res.modules


# conformance scenario missing-required-concepts of concepts:required-concepts
def test_missing(tmp_path):
    res = run(tmp_path, {
        "main.plain": fm(**{"import": ["shared"]}) + BODY,
        "shared.plain": fm(required_concepts=[":Task:", ":Board:"])
        + "***implementation reqs***\n\n- :Implementation: handles each :Task: on a :Board:.\n",
    })
    exp = [("required-concept-not-defined", {"concepts": [":Task:", ":Board:"]}, {"file": "main.plain"})]
    assert finds(res) == exp, (exp, finds(res))


# conformance scenario one-definition-two-requirements of concepts:required-concepts
def test_one_definition_two_requirements(tmp_path):
    res = run(tmp_path, {
        "main.plain": fm(**{"import": ["first", "second"]}) + "***definitions***\n\n- :Task: is a unit of work.\n\n" + BODY,
        "first.plain": req("f", "handles each :Task:."),
        "second.plain": req("s", "stores each :Task:."),
    })
    assert finds(res) == [], finds(res)
    assert [x["name"] for x in res.modules] == ["main"], res.modules


# conformance scenario required-by-two-imports-listed-once of concepts:required-concepts
def test_listed_once(tmp_path):
    res = run(tmp_path, {
        "main.plain": fm(**{"import": ["first", "second"]}) + BODY,
        "first.plain": req("f", "handles each :Task:."),
        "second.plain": req("s", "stores each :Task:."),
    })
    exp = [("required-concept-not-defined", {"concepts": [":Task:"]}, {"file": "main.plain"})]
    assert finds(res) == exp, (exp, finds(res))
