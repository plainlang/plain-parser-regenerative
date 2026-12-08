# conformance tests of concepts:received-use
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


def exp(names):
    return "exported_concepts:\n" + "".join(f'  - ":{n}:"\n' for n in names)


def run(tmp_path, files):
    for n, t in files.items():
        (tmp_path / n).write_text(t)
    return read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)


ALPHA = "***definitions***\n\n- :Alpha: is the first letter.\n\n"


# conformance scenario home-of-used-concept-required of concepts:received-use
def test_home_of_used_concept_required(tmp_path):
    res = run(tmp_path, {
        "main.plain": "---\nrequires:\n  - root\n  - middle\n---\n" + MAIN,
        "middle.plain": "---\nrequires:\n  - root\n" + exp(["Beta"]) + "---\n"
        "***definitions***\n\n- :Beta: is made of :Alpha:.\n\n" + tail("middle"),
        "root.plain": "---\n" + exp(["Alpha"]) + "---\n" + ALPHA + tail("root"),
    })
    assert [m["name"] for m in res.modules] == ["root", "middle", "main"]
    defs = res.modules[2]["tree"]["definitions"]
    assert [d["markdown"] for d in defs] == [
        "- :Alpha: is the first letter.",
        "- :Beta: is made of :Alpha:.",
    ], defs
    assert res.findings == [], res.findings


# conformance scenario home-of-used-concept-not-required of concepts:received-use
def test_home_of_used_concept_not_required(tmp_path):
    res = run(tmp_path, {
        "main.plain": "---\nrequires:\n  - middle\n---\n" + MAIN,
        "middle.plain": "---\nrequires:\n  - root\n" + exp(["Beta"]) + "---\n"
        "***definitions***\n\n- :Beta: is made of :Alpha:.\n\n" + tail("middle"),
        "root.plain": "---\nrequires:\n  - base\n" + exp(["Alpha"]) + "---\n" + ALPHA + tail("root"),
        "base.plain": "---\n" + exp(["Alpha"]) + "---\n" + ALPHA + tail("base"),
    })
    got = [(f.name, f.fields, f.about) for f in res.findings]
    want = [(
        "definition-from-requires-uses-concept-not-required",
        {"concepts": [":Alpha:"], "definitions": ["- :Beta: is made of :Alpha:."], "homes": ["base"]},
        {"file": "main.plain"},
    )]
    assert got == want, (want, got)


# conformance scenario every-unseen-concept-at-once of concepts:received-use
def test_every_unseen_concept_at_once(tmp_path):
    res = run(tmp_path, {
        "main.plain": "---\nrequires:\n  - middle\n---\n" + MAIN,
        "middle.plain": "---\nrequires:\n  - root\n" + exp(["Beta"]) + "---\n"
        "***definitions***\n\n- :Beta: is made of :Gamma: and :Alpha:.\n\n" + tail("middle"),
        "root.plain": "---\n" + exp(["Alpha", "Gamma"]) + "---\n" + ALPHA
        + "- :Gamma: is the third letter.\n\n" + tail("root"),
    })
    d = "- :Beta: is made of :Gamma: and :Alpha:."
    got = [(f.name, f.fields, f.about) for f in res.findings]
    want = [(
        "definition-from-requires-uses-concept-not-required",
        {"concepts": [":Gamma:", ":Alpha:"], "definitions": [d, d], "homes": ["root", "root"]},
        {"file": "main.plain"},
    )]
    assert got == want, (want, got)
