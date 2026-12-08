# conformance tests of chain:exported-concepts
# acceptance tests of chain:exported-concepts
from plain_parser import read_project

REQS = """***implementation reqs***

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
    exp = sorted(expected, key=repr)
    assert got == exp, f"expected {exp}, got {got}"


# conformance scenario export-imported-definition of chain:exported-concepts
def test_export_imported_definition(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nimport:\n  - glossary\nexported_concepts:\n  - \":Task:\"\n---\n" + REQS,
            "glossary.plain": "***definitions***\n\n- :Task: is a unit of work.\n\n***implementation reqs***\n\n- :Implementation: follows the glossary rule.\n",
        },
    )
    _check(res, [])
    assert [m["name"] for m in res.modules] == ["main"]
    assert res.modules[0]["tree"]["definitions"] == [
        {"markdown": "- :Task: is a unit of work."}
    ], res.modules


# conformance scenario export-block-list-entry of chain:exported-concepts
def test_export_block_list_entry(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nexported_concepts:\n  - :Task:\n---\n***definitions***\n\n- :Task: is a unit of work.\n\n" + REQS,
        },
    )
    _check(res, [])
    assert [m["name"] for m in res.modules] == ["main"]
    assert res.modules[0]["tree"]["definitions"] == [
        {"markdown": "- :Task: is a unit of work."}
    ], res.modules


# conformance scenario export-undefined of chain:exported-concepts
def test_export_undefined(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nexported_concepts:\n  - \":Board:\"\n---\n***definitions***\n\n- :Task: is a unit of work.\n\n" + REQS,
        },
    )
    _check(
        res,
        [
            (
                "undefined-concept-exported",
                {"concept": ":Board:"},
                {"file": "main.plain"},
            )
        ],
    )


# conformance scenario export-predefined of chain:exported-concepts
def test_export_predefined(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nexported_concepts:\n  - \":Implementation:\"\n---\n" + REQS,
        },
    )
    _check(
        res,
        [
            (
                "predefined-concept-exported",
                {"concept": ":Implementation:"},
                {"file": "main.plain"},
            )
        ],
    )


# conformance scenario entry-checked-no-further of chain:exported-concepts
def test_entry_checked_no_further(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nexported_concepts:\n  - \":Board: the board\"\n---\n***definitions***\n\n- :Task: is a unit of work.\n\n" + REQS,
        },
    )
    _check(
        res,
        [
            (
                "concept-list-item-not-one-concept",
                {
                    "directive": "exported_concepts",
                    "entry": "- :Board: the board",
                },
                {"file": "main.plain"},
            )
        ],
    )


# conformance scenario imported-and-own-exports of chain:exported-concepts
def test_imported_and_own_exports(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nimport:\n  - glossary\nexported_concepts:\n  - \":Plan:\"\n---\n***definitions***\n\n- :Task: is a unit of work.\n\n" + REQS,
            "glossary.plain": "---\nexported_concepts:\n  - \":Board:\"\n---\n***implementation reqs***\n\n- :Implementation: follows the glossary rule.\n",
        },
    )
    _check(
        res,
        [
            (
                "undefined-concept-exported",
                {"concept": ":Board:"},
                {"file": "glossary.plain"},
            ),
            (
                "undefined-concept-exported",
                {"concept": ":Plan:"},
                {"file": "main.plain"},
            ),
        ],
    )


# acceptance scenario unmerged-import-hides-export of chain:exported-concepts
def test_unmerged_import_hides_export(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nimport:\n  - glossary\nexported_concepts:\n  - \":Task:\"\n  - \":Implementation:\"\n---\n" + REQS,
        },
    )
    _check(
        res,
        [
            ("module-not-found", {"module": "glossary"}, {"file": "main.plain"}),
            (
                "predefined-concept-exported",
                {"concept": ":Implementation:"},
                {"file": "main.plain"},
            ),
        ],
    )
