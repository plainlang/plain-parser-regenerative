# conformance tests of chain:received-definitions
from plain_parser import read_project

IMPL = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


def fm(requires, exported=()):
    s = "---\n"
    if requires:
        s += "requires:\n" + "".join(f"  - {r}\n" for r in requires)
    if exported:
        s += "exported_concepts:\n" + "".join(f'  - ":{e}:"\n' for e in exported)
    return s + "---\n"


def other(defs, rule, step):
    d = "***definitions***\n\n" + "".join(f"- :{n}: {t}\n" for n, t in defs) + "\n"
    return d + f"***implementation reqs***\n\n- :Implementation: follows the {rule} rule.\n\n***functional specs***\n\n# {step}\n:Implementation: does the {step} step.\n"


def run(tmp_path, files):
    for n, t in files.items():
        (tmp_path / f"{n}.plain").write_text(t)
    res = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)
    assert res.findings == [], res.findings
    return res.modules


def defs(m):
    return [i["markdown"] for i in m["tree"]["definitions"]]


# conformance scenario ancestor-exports-not-received of chain:received-definitions
def test_ancestor_exports_not_received(tmp_path):
    mods = run(tmp_path, {
        "main": fm(["middle"]) + IMPL,
        "middle": fm(["root"], ["Beta"]) + other([("Beta", "is the second letter.")], "middle", "middle-step"),
        "root": fm([], ["Alpha"]) + other([("Alpha", "is the first letter.")], "root", "root-step"),
    })
    assert [m["name"] for m in mods] == ["root", "middle", "main"], mods
    assert defs(mods[2]) == ["- :Beta: is the second letter."], mods[2]


# conformance scenario unexported-definition-not-received of chain:received-definitions
def test_unexported_definition_not_received(tmp_path):
    mods = run(tmp_path, {
        "main": fm(["base"]) + "***definitions***\n\n- :Task: is a unit of work.\n\n" + IMPL,
        "base": fm([], ["Mid"]) + other([("Alpha", "is the first letter."), ("Mid", "is a middle letter.")], "base", "base-step"),
    })
    assert [m["name"] for m in mods] == ["base", "main"], mods
    assert defs(mods[0]) == ["- :Alpha: is the first letter.", "- :Mid: is a middle letter."], mods[0]
    assert defs(mods[1]) == ["- :Task: is a unit of work.", "- :Mid: is a middle letter."], mods[1]


# conformance scenario identical-definition-kept-once of chain:received-definitions
def test_identical_definition_kept_once(tmp_path):
    mods = run(tmp_path, {
        "main": fm(["root"]) + "***definitions***\n\n- :Alpha: is the first letter.\n\n" + IMPL,
        "root": fm([], ["Alpha"]) + other([("Alpha", "is the first letter.")], "root", "root-step"),
    })
    assert [m["name"] for m in mods] == ["root", "main"], mods
    assert defs(mods[1]) == ["- :Alpha: is the first letter."], mods[1]


# conformance scenario received-in-export-order of chain:received-definitions
def test_received_in_export_order(tmp_path):
    mods = run(tmp_path, {
        "main": fm(["base"]) + "***definitions***\n\n- :Zed: is the last letter.\n\n" + IMPL,
        "base": fm([], ["Mid", "Alpha"]) + other([("Alpha", "is the first letter."), ("Mid", "is a middle letter.")], "base", "base-step"),
    })
    assert [m["name"] for m in mods] == ["base", "main"], mods
    assert defs(mods[1]) == ["- :Zed: is the last letter.", "- :Mid: is a middle letter.", "- :Alpha: is the first letter."], mods[1]


# conformance scenario received-in-requires-list-order of chain:received-definitions
def test_received_in_requires_list_order(tmp_path):
    mods = run(tmp_path, {
        "main": fm(["zmid", "abase"]) + IMPL,
        "zmid": fm(["abase"], ["Beta"]) + other([("Beta", "is the second letter.")], "middle", "middle-step"),
        "abase": fm([], ["Alpha"]) + other([("Alpha", "is the first letter.")], "root", "root-step"),
    })
    assert [m["name"] for m in mods] == ["abase", "zmid", "main"], mods
    assert defs(mods[2]) == ["- :Beta: is the second letter.", "- :Alpha: is the first letter."], mods[2]
