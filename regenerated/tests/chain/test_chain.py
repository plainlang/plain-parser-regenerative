# conformance tests of chain:single-module-chain
# conformance tests of chain:imports
from plain_parser import read_project

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


def _w(p, text):
    p.write_text(text)


# conformance scenario single-module-read of chain:single-module-chain
def test_single_module_read(tmp_path):
    _w(tmp_path / "main.plain", WF)
    res = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)
    assert res.findings == [], res.findings
    assert len(res.modules) == 1, res.modules
    m = res.modules[0]
    assert m["name"] == "main", m
    t = m["tree"]
    assert [i["markdown"] for i in t["implementation reqs"]] == [
        "- :Implementation: is built from this module alone."
    ], t
    fs = t["functional specs"]
    assert len(fs) == 1 and fs[0]["id"] == "entry-point", fs
    assert fs[0]["markdown"] == ":Implementation: has an entry point.", fs


# conformance scenario imports-merged-once of chain:imports
def test_imports_merged_once(tmp_path):
    def mod(imp, req, text):
        fm = "---\n"
        if imp:
            fm += "import:\n" + "".join(f"  - {i}\n" for i in imp)
        if req:
            fm += "requires:\n" + "".join(f"  - {i}\n" for i in req)
        return fm + "---\n***implementation reqs***\n\n- :Implementation: " + text + "\n"

    _w(tmp_path / "main.plain", "---\nimport:\n  - first\n  - second\n---\n" + WF)
    _w(tmp_path / "first.plain", mod(["shared"], None, "follows the first rule."))
    _w(tmp_path / "second.plain", mod(["shared"], None, "follows the second rule."))
    _w(tmp_path / "shared.plain", mod(None, ["gone"], "follows the shared rule."))
    res = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)
    assert res.findings == [], res.findings
    assert len(res.modules) == 1, res.modules
    assert res.modules[0]["name"] == "main"
    got = [i["markdown"] for i in res.modules[0]["tree"]["implementation reqs"]]
    assert got == [
        "- :Implementation: follows the shared rule.",
        "- :Implementation: follows the first rule.",
        "- :Implementation: follows the second rule.",
        "- :Implementation: is built from this module alone.",
    ], got
