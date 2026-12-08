# conformance tests of module-structure:test-section-guard
from plain_parser import read_module

WF = (
    "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
    "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
)
WITH_ACC = WF.replace(
    "***functional specs***", "***acceptance tests***\n\n***functional specs***"
)


def _read(tmp_path, text):
    return read_module(str(tmp_path / "main.plain"), text, [str(tmp_path)])


def _found(res):
    return sorted(
        (f.name, sorted(f.fields.items()), sorted(f.about.items())) for f in res.findings
    )


def _guard(heading):
    return ("test-section-in-module", [("heading", heading)], [("file", "main.plain")])


# conformance scenario marker-named-in-body of module-structure:test-section-guard
def test_marker_named_in_body(tmp_path):
    text = WF.replace(
        "has an entry point.",
        "has an entry point, and `***acceptance tests***` is not a section here.",
    )
    assert _found(_read(tmp_path, text)) == []


# conformance scenario acceptance-tests-line of module-structure:test-section-guard
def test_acceptance_tests_line(tmp_path):
    lines = WITH_ACC.split("\n")
    lines[4] += "  "
    res = _read(tmp_path, "\n".join(lines))
    assert _found(res) == [_guard("acceptance tests")]


# conformance scenario both-test-section-lines of module-structure:test-section-guard
def test_both_test_section_lines(tmp_path):
    text = (
        WF
        + "\n> A note.\n***conformance tests***\n\n"
        + '{% assign t = "***acceptance tests***" %}{{ t }}\n\n'
        + "{{ t | code_variable }}\n"
    )
    res = _read(tmp_path, text)
    assert _found(res) == sorted(
        [_guard("conformance tests"), _guard("acceptance tests"), _guard("acceptance tests")]
    )


# conformance scenario tab-indented-line of module-structure:test-section-guard
def test_tab_indented_line(tmp_path):
    res = _read(tmp_path, WF + "\t***acceptance tests***\n")
    assert _found(res) == [_guard("acceptance tests")]


# conformance scenario inside-fence of module-structure:test-section-guard
def test_inside_fence(tmp_path):
    text = WF + "\n```\n***acceptance tests***\n```\n"
    assert _found(_read(tmp_path, text)) == [_guard("acceptance tests")]


# acceptance scenario liquid-before-test-section-guard of module-structure:test-section-guard
def test_liquid_before_test_section_guard(tmp_path):
    res = _read(tmp_path, WITH_ACC + "\n{{ missing }}\n")
    assert [(f.name, f.fields.get("template"), f.about) for f in res.findings] == [
        ("undefined-liquid-variable", "main", {"file": "main.plain"})
    ]
    assert all("engine_message" in f.fields for f in res.findings)


# acceptance scenario test-section-guard-before-blocks of module-structure:test-section-guard
def test_test_section_guard_before_blocks(tmp_path):
    res = _read(tmp_path, "Stray text.\n\n" + WITH_ACC)
    assert _found(res) == [_guard("acceptance tests")]
