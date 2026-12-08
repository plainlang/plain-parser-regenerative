# conformance tests of module-structure:item-text
from plain_parser import read_module

HEAD = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"


def _run(tmp_path, main):
    return read_module(str(tmp_path / "main.plain"), main, [str(tmp_path)])


def _items(res, section):
    return [dict(i) for i in res.tree[section]]


# conformance scenario nested-item-text of module-structure:item-text
def test_nested_item_text(tmp_path):
    main = (
        "***implementation reqs***\n\n"
        "- :Implementation: is built from this module alone.\n"
        "  - It has one file.\n    - The file is small.\n"
        "- :Implementation: reads one module.\n\n  It reads it once.\n\n"
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
    )
    res = _run(tmp_path, main)
    assert res.findings == [], res.findings
    got = [i["markdown"] for i in res.tree["implementation reqs"]]
    assert got == [
        "- :Implementation: is built from this module alone.\n  - It has one file.\n    - The file is small.",
        "- :Implementation: reads one module.\n\n  It reads it once.",
    ], got


# conformance scenario body-text of module-structure:item-text
def test_body_text(tmp_path):
    main = HEAD + (
        "***functional specs***\n\n# entry-point\n"
        ":Implementation: has an entry point\nthat spans two lines.\n"
        "- It prints `hello`.\n  - It prints nothing else.\n\n"
        ":Implementation: has a second paragraph.\n"
    )
    res = _run(tmp_path, main)
    assert res.findings == [], res.findings
    fs = res.tree["functional specs"]
    assert len(fs) == 1, fs
    exp = {
        "id": "entry-point",
        "markdown": ":Implementation: has an entry point\nthat spans two lines.\n- It prints `hello`.\n  - It prints nothing else.\n\n:Implementation: has a second paragraph.",
        "linked_resources": [],
        "conformance_tests": [],
        "acceptance_tests": [],
    }
    got = {k: fs[0].get(k) for k in exp}
    assert got == exp, fs[0]


# conformance scenario comment-in-body of module-structure:item-text
def test_comment_in_body(tmp_path):
    main = HEAD + (
        "***functional specs***\n\n# entry-point\n"
        ":Implementation: has an entry point.\n\n> A comment.\n"
    )
    res = _run(tmp_path, main)
    assert res.findings == [], res.findings
    fs = res.tree["functional specs"]
    assert len(fs) == 1, fs
    exp = {
        "id": "entry-point",
        "markdown": ":Implementation: has an entry point.",
        "linked_resources": [],
        "conformance_tests": [],
        "acceptance_tests": [],
    }
    got = {k: fs[0].get(k) for k in exp}
    assert got == exp, fs[0]


# conformance scenario base64-finding-keeps-tree of module-structure:item-text
def test_base64_finding_keeps_tree(tmp_path):
    with open("resources/fixtures/well-formed-module.txt", encoding="utf-8") as h:
        wf = h.read()
    lines = wf.split("\n")
    if lines[-1] == "":
        lines.pop()
        tail = "\n"
    else:
        tail = ""
    lines[-1] += " " + "A" * 8192
    res = _run(tmp_path, "\n".join(lines) + tail)
    got = [(f.name, f.fields, f.about) for f in res.findings]
    assert got == [("base64-data-in-plain-file", {"length": 8192}, {"file": "main.plain"})], got
    assert res.tree is not None, "tree missing"
    items = [i["markdown"] for i in res.tree["implementation reqs"]]
    assert items == ["- :Implementation: is built from this module alone."], items
