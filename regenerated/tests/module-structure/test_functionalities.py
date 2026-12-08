# conformance tests of module-structure:functionalities
from plain_parser import read_module

IMPL = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
FS = "***functional specs***\n\n"
EP = "# entry-point\n:Implementation: has an entry point.\n"
F = "functional specs"
I = "implementation reqs"


def _read(tmp_path, text):
    return read_module(str(tmp_path / "main.plain"), text, [str(tmp_path)])


def _found(res):
    return sorted(
        (f.name, sorted(f.fields.items()), sorted(f.about.items())) for f in res.findings
    )


def _f(name, fields, **about):
    about["file"] = "main.plain"
    return (name, sorted(fields.items()), sorted(about.items()))


def _step(i, text):
    return {"id": i, "markdown": text, "linked_resources": [],
            "conformance_tests": [], "acceptance_tests": []}


# conformance scenario liquid-writes-functionality of module-structure:functionalities
def test_liquid_writes_functionality(tmp_path):
    text = (
        '{% assign second = "step-2" %}{% assign third = "step-3" %}\n' + IMPL + FS + EP
        + "\n# {{ second }}\n:Implementation: does the second step.\n"
        + "\n# {{ third | code_variable }}\n:Implementation: does the third step.\n"
    )
    res = _read(tmp_path, text)
    assert res.findings == []
    assert res.tree[F] == [
        _step("entry-point", ":Implementation: has an entry point."),
        _step("step-2", ":Implementation: does the second step."),
        _step("step-3", ":Implementation: does the third step."),
    ]


# conformance scenario heading-outside-functional-specs of module-structure:functionalities
def test_heading_outside_functional_specs(tmp_path):
    res = _read(tmp_path, IMPL + "# entry-point\n\n" + FS + EP)
    assert _found(res) == [_f("heading-outside-functional-specs", {"raw": "entry-point"}, section=I)]


# conformance scenario heading-level-two of module-structure:functionalities
def test_heading_level_two(tmp_path):
    res = _read(tmp_path, IMPL + FS + "## entry-point\n:Implementation: has an entry point.\n")
    assert _found(res) == [
        _f("heading-not-level-one", {"level": 2, "raw": "entry-point"}, section=F)]


# conformance scenario invalid-func-id of module-structure:functionalities
def test_invalid_func_id(tmp_path):
    res = _read(tmp_path, IMPL + FS + "# Entry_Point\n:Implementation: has an entry point.\n")
    assert _found(res) == [_f("invalid-func-id", {"raw": "Entry_Point"}, section=F)]


# conformance scenario functionality-without-body of module-structure:functionalities
def test_functionality_without_body(tmp_path):
    res = _read(tmp_path, IMPL + FS + "# entry-point\n\n# second-step\n:Implementation: has a second step.\n")
    assert _found(res) == [
        _f("functionality-without-body", {"func_id": "entry-point"}, section=F, func_id="entry-point")]


# conformance scenario setext-heading-in-body of module-structure:functionalities
def test_setext_heading_in_body(tmp_path):
    text = (
        IMPL + FS + EP + "\nentry-point\n===========\n\n<details>\n# second-step\n"
        ":Implementation: does a second step.\n# third-step\n\n<!--\n***test reqs***\n-->\n\n"
        "<details>\n<summary>Example</summary>\n```plain\n# fourth-step\n```\n</details>\n\n"
        "```\n# not-a-step\n```\n"
    )
    res = _read(tmp_path, text)
    a = dict(section=F, func_id="entry-point")
    assert _found(res) == sorted([
        _f("underlined-heading", {"raw": "entry-point"}, **a),
        _f("line-inside-html-block", {}, **a),
        _f("line-inside-html-block", {}, **a),
        _f("line-inside-html-block", {}, **a),
    ])


# conformance scenario setext-heading-in-list-item of module-structure:functionalities
def test_setext_heading_in_list_item(tmp_path):
    text = ("***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
            "  Title\n  -----\n\n" + FS + EP)
    res = _read(tmp_path, text)
    assert _found(res) == [_f("underlined-heading", {"raw": "Title"}, section=I, item=1)]


# conformance scenario setext-heading-outside-functional-specs of module-structure:functionalities
def test_setext_heading_outside_functional_specs(tmp_path):
    res = _read(tmp_path, IMPL + "entry-point\n===========\n\n" + FS + EP)
    assert _found(res) == [_f("block-outside-functional-specs", {"raw": "entry-point"}, section=I)]


# conformance scenario duplicate-and-empty-body of module-structure:functionalities
def test_duplicate_and_empty_body(tmp_path):
    res = _read(tmp_path, IMPL + FS + "# entry-point\n\n" + EP + "\n- > A note.\n")
    a = dict(section=F, func_id="entry-point")
    assert _found(res) == sorted([
        _f("duplicate-func-id", {"func_id": "entry-point"}, **a),
        _f("functionality-without-body", {"func_id": "entry-point"}, **a),
        _f("list-item-empty-or-starts-with-comment", {}, **a),
    ])


# conformance scenario fault-under-first-functionality of module-structure:functionalities
def test_fault_under_first_functionality(tmp_path):
    text = (IMPL + FS + "# first-step\n:Implementation: does a first step.\n\nNotes\n-----\n\n"
            "- > A note.\n\n## Details\n\n- > Another note.\n\n"
            "# second-step\n:Implementation: does a second step.\n")
    res = _read(tmp_path, text)
    a = dict(section=F, func_id="first-step")
    assert _found(res) == sorted([
        _f("underlined-heading", {"raw": "Notes"}, **a),
        _f("list-item-empty-or-starts-with-comment", {}, **a),
        _f("heading-not-level-one", {"level": 2, "raw": "Details"}, section=F),
        _f("list-item-empty-or-starts-with-comment", {}, section=F),
    ])


# acceptance scenario heading-with-several-faults of module-structure:functionalities
def test_heading_with_several_faults(tmp_path):
    text = ("***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
            "## Bad_Id\n\n" + FS + EP)
    res = _read(tmp_path, text)
    assert _found(res) == [_f("heading-outside-functional-specs", {"raw": "Bad_Id"}, section=I)]


# acceptance scenario level-two-heading-hides-empty-body of module-structure:functionalities
def test_level_two_heading_hides_empty_body(tmp_path):
    res = _read(tmp_path, IMPL + FS + "# entry-point\n## details\n:Implementation: has an entry point.\n")
    assert _found(res) == [_f("heading-not-level-one", {"level": 2, "raw": "details"}, section=F)]
