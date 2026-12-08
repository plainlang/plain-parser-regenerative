# conformance tests of module-structure:section-order
from plain_parser import read_module

IMPL = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
FUNC = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def _read(tmp_path, text):
    return read_module(str(tmp_path / "main.plain"), text, [str(tmp_path)])


def _found(res):
    return sorted(
        (f.name, sorted(f.fields.items()), sorted(f.about.items())) for f in res.findings
    )


# conformance scenario sections-any-order of module-structure:section-order
def test_sections_any_order(tmp_path):
    text = "***test reqs***\n\n- :Implementation: is tested by hand.\n\n" + IMPL + FUNC
    res = _read(tmp_path, text)
    assert res.findings == []
    assert res.tree["test reqs"] == [{"markdown": "- :Implementation: is tested by hand."}]


# conformance scenario repeated-section of module-structure:section-order
def test_repeated_section(tmp_path):
    text = IMPL + IMPL.rstrip("\n") + "\n- > A note.\n\n" + FUNC
    res = _read(tmp_path, text)
    sec = ("section", "implementation reqs")
    assert _found(res) == sorted([
        ("duplicate-section", [("heading", "implementation reqs")],
         sorted([("file", "main.plain"), sec])),
        ("list-item-empty-or-starts-with-comment", [],
         sorted([("file", "main.plain"), sec, ("item", 3)])),
    ])


# conformance scenario definitions-not-first of module-structure:section-order
def test_definitions_not_first(tmp_path):
    text = IMPL + "***definitions***\n\n- :Task: is a unit of work.\n\n" + FUNC
    res = _read(tmp_path, text)
    assert _found(res) == [
        ("definitions-section-not-first", [],
         [("file", "main.plain"), ("section", "implementation reqs")])
    ]


# acceptance scenario second-definitions-marker of module-structure:section-order
def test_second_definitions_marker(tmp_path):
    text = (
        "***definitions***\n\n- :Task: is a unit of work.\n\n"
        "***definitions***\n\n- :Board: is a set of tasks.\n\n" + IMPL + FUNC
    )
    res = _read(tmp_path, text)
    assert _found(res) == [
        ("duplicate-section", [("heading", "definitions")],
         [("file", "main.plain"), ("section", "definitions")])
    ]
