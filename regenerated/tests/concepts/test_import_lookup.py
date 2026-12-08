# conformance tests of chain:import-lookup
import os

from plain_parser import read_project

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


def _main(imp):
    return f"---\nimport:\n  - {imp}\n---\n" + WF


def _run(tmp_path, files, templates=False):
    for name, data in files.items():
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, bytes):
            p.write_bytes(data)
        else:
            p.write_text(data.replace("<Task>", ":Task:"))
    dirs = [str(tmp_path)]
    if templates:
        dirs.append(str(tmp_path / "templates"))
    return read_project(str(tmp_path / "main.plain"), dirs, [], False, False)


def _f(res):
    return sorted(
        ((f.name, f.fields, f.about) for f in res.findings), key=repr
    )


# conformance scenario import-subdirectory-name of chain:import-lookup
def test_import_subdirectory_name(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": _main("lib/shared"),
            "lib/shared.plain": "***implementation reqs***\n\n- :Implementation: follows the shared rule.\n",
        },
    )
    assert res.findings == [], res.findings
    assert len(res.modules) == 1 and res.modules[0]["name"] == "main", res.modules
    got = [i["markdown"] for i in res.modules[0]["tree"]["implementation reqs"]]
    assert got == [
        "- :Implementation: follows the shared rule.",
        "- :Implementation: is built from this module alone.",
    ], got


# conformance scenario import-include-from-template-dir of chain:import-lookup
def test_import_include_from_template_dir(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": _main("library"),
            "library.plain": '***definitions***\n\n{% include "glossary.plain" %}\n\n***implementation reqs***\n\n- :Implementation: follows the library rule.\n',
            "templates/glossary.plain": "- <Task> is a unit of work.\n",
        },
        templates=True,
    )
    assert res.findings == [], res.findings
    assert len(res.modules) == 1 and res.modules[0]["name"] == "main", res.modules
    t = res.modules[0]["tree"]
    assert [i["markdown"] for i in t["definitions"]] == ["- :Task: is a unit of work."], t
    assert [i["markdown"] for i in t["implementation reqs"]] == [
        "- :Implementation: follows the library rule.",
        "- :Implementation: is built from this module alone.",
    ], t


# conformance scenario import-include-not-found of chain:import-lookup
def test_import_include_not_found(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": _main("lib/library"),
            "lib/library.plain": '***definitions***\n\n{% include "glossary.plain" %}\n\n***implementation reqs***\n\n- :Implementation: follows the library rule.\n',
        },
    )
    got = [
        (f.name, {k: v for k, v in f.fields.items() if k != "engine_message"}, f.about)
        for f in res.findings
    ]
    assert got == [
        (
            "included-template-not-found",
            {"template": "glossary.plain"},
            {"file": "lib/library.plain"},
        )
    ], got


# conformance scenario imported-not-utf8 of chain:import-lookup
def test_imported_not_utf8(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": _main("lib/shared"),
            "lib/shared.plain": b"***implementation reqs***\n\n- :Implementation: follows the shared rule. It serves caf\xe9",
        },
    )
    assert _f(res) == [("file-not-utf8", {}, {"file": "lib/shared.plain"})], res.findings
