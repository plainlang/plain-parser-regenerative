# conformance tests of module-structure:well-formed-module
# conformance tests of module-structure:section-markers
from dataclasses import fields as dc_fields

from plain_parser import read_module

WF = (
    "***implementation reqs***\n\n"
    "- :Implementation: is built from this module alone.\n\n"
    "***functional specs***\n\n"
    "# entry-point\n:Implementation: has an entry point.\n"
)


def _run(tmp_path, main):
    return read_module(str(tmp_path / "main.plain"), main, [str(tmp_path)])


def _found(res):
    return [(f.name, f.fields, f.about) for f in res.findings]


# conformance scenario well-formed-module-read of module-structure:well-formed-module
def test_well_formed_module_read(tmp_path):
    res = _run(tmp_path, WF)
    expected = {
        "name": "main",
        "frontmatter": {},
        "text": WF,
        "included_templates": {},
        "code_variables": [],
        "tree": {
            "implementation reqs": [
                {"markdown": "- :Implementation: is built from this module alone."}
            ],
            "functional specs": [
                {
                    "id": "entry-point",
                    "markdown": ":Implementation: has an entry point.",
                    "linked_resources": [],
                    "conformance_tests": [],
                    "acceptance_tests": [],
                }
            ],
        },
        "findings": [],
    }
    got = {f.name: getattr(res, f.name) for f in dc_fields(res) if getattr(res, f.name) is not None}
    assert got == expected, got


# conformance scenario escaped-asterisk-is-text of module-structure:section-markers
def test_escaped_asterisk_is_text(tmp_path):
    main = (
        '{% assign s = "implementation reqs" %}\n'
        "***implementation\\*reqs <b>(old)</b>***\n\n"
        "***{{ s | code_variable }}***\n\n"
        "- :Implementation: is built from this module alone.\n\n"
        "***functional specs***\n\n"
        "# entry-point\n:Implementation: has an entry point.\n"
    )
    res = _run(tmp_path, main)
    assert _found(res) == [
        (
            "unknown-section",
            {"heading": "implementation*reqs <b>(old)</b>"},
            {"file": "main.plain"},
        )
    ], _found(res)


# conformance scenario inline-construct-marker-is-text of module-structure:section-markers
def test_inline_construct_marker_is_text(tmp_path):
    lines = (
        "***a *b* c***\n\n"
        "***implementation reqs***\n\n"
        "- :Implementation: is built from this module alone.\n\n"
        "***`implementation reqs`***\n\n"
        "***functional specs***\n\n"
        "# entry-point\n:Implementation: has an entry point.\n"
    ).split("\n")
    lines[2] += "  "
    res = _run(tmp_path, "\n".join(lines))
    got = _found(res)
    exp = [
        (
            "text-outside-functional-specs",
            {"raw": "implementation reqs"},
            {"file": "main.plain", "section": "implementation reqs"},
        ),
        ("text-outside-functional-specs", {"raw": "a b c"}, {"file": "main.plain"}),
    ]
    assert sorted(map(repr, got)) == sorted(map(repr, exp)), got
