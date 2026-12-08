# conformance tests of chain:import-checks
# acceptance tests of chain:import-checks
from plain_parser import read_project

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


def _run(tmp_path, files):
    for name, data in files.items():
        (tmp_path / name).write_text(data)
    return read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)


def _check(res, expected):
    got = sorted(((f.name, f.fields, f.about) for f in res.findings), key=repr)
    got = [
        (n, {k: v for k, v in fl.items() if k != "engine_message"}, a)
        for n, fl, a in got
    ]
    exp = sorted(expected, key=repr)
    assert got == exp, f"expected {exp}, got {got}"


# conformance scenario circular-import of chain:import-checks
def test_circular_import(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nimport:\n  - first\n---\n" + WF,
            "first.plain": "---\nimport:\n  - second\n---\n***implementation reqs***\n\n- :Implementation: follows the first rule.\n",
            "second.plain": "---\nimport:\n  - first\n---\n***implementation reqs***\n\n- :Implementation: follows the second rule.\n\nStray paragraph.\n",
        },
    )
    _check(
        res,
        [
            (
                "text-outside-functional-specs",
                {"raw": "Stray paragraph."},
                {"file": "second.plain", "section": "implementation reqs"},
            ),
            ("circular-import", {"module": "second"}, {"file": "first.plain"}),
            ("circular-import", {"module": "first"}, {"file": "second.plain"}),
        ],
    )


# conformance scenario importer-on-its-own-path of chain:import-checks
def test_importer_on_its_own_path(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nimport:\n  - mid\n---\n" + WF,
            "mid.plain": "---\nimport:\n  - main\n---\n***implementation reqs***\n\n- :Implementation: follows the mid rule.\n",
        },
    )
    _check(
        res,
        [
            ("circular-import", {"module": "mid"}, {"file": "main.plain"}),
            ("circular-import", {"module": "main"}, {"file": "mid.plain"}),
            (
                "imported-module-with-functional-specs",
                {"module": "main"},
                {"file": "mid.plain"},
            ),
        ],
    )


# conformance scenario imported-functional-specs of chain:import-checks
def test_imported_functional_specs(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nimport:\n  - shared\n  - [x]\n---\n" + WF,
            "shared.plain": "***implementation reqs***\n\n- :Implementation: follows the shared rule.\n\n***functional specs***\n\n# shared-step\n:Implementation: does the shared step.\n",
        },
    )
    _check(
        res,
        [
            (
                "import-or-requires-item-not-module-name",
                {"directive": "import"},
                {"file": "main.plain"},
            ),
            (
                "imported-module-with-functional-specs",
                {"module": "shared"},
                {"file": "main.plain"},
            ),
        ],
    )


# conformance scenario own-liquid-and-missing-import of chain:import-checks
def test_own_liquid_and_missing_import(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nimport:\n  - missing\n---\n"
            + WF.replace("entry point.", "entry point. It is named {{ name }}.")
        },
    )
    _check(
        res,
        [
            ("undefined-liquid-variable", {"template": "main"}, {"file": "main.plain"}),
            ("module-not-found", {"module": "missing"}, {"file": "main.plain"}),
        ],
    )


# acceptance scenario imported-empty-functional-specs of chain:import-checks
def test_imported_empty_functional_specs(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nimport:\n  - shared\n---\n" + WF,
            "shared.plain": "***implementation reqs***\n\n- :Implementation: follows the shared rule.\n\n***functional specs***\n",
        },
    )
    _check(
        res,
        [
            (
                "functional-specs-without-functionality",
                {},
                {"file": "shared.plain", "section": "functional specs"},
            )
        ],
    )
