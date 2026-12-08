from plain_parser import read_project

_IMPL = "***implementation reqs***\n\n- r\n\n"
_FUNC = "***functional specs***\n\n# f\nbody\n"


def _w(tmp_path, name, text):
    (tmp_path / name).write_text(text)


def _read(tmp_path):
    return read_project("main.plain", [str(tmp_path)], [], False, False)


def test_undefined_concept(tmp_path):
    _w(tmp_path, "main.plain", "***definitions***\n\n- :A: a\n\n***implementation reqs***\n\n- uses :A: and :Q: and :UnitTests:\n\n***functional specs***\n\n# f\nbody :Z:\n")
    r = _read(tmp_path)
    got = [(f.name, f.fields, f.about, f.line) for f in r.findings]
    assert got == [
        ("undefined-concept", {"concept": ":Q:", "markdown": "- uses :A: and :Q: and :UnitTests:", "chain_modules": ["main"]},
         {"file": "main.plain", "section": "implementation reqs", "item": 1}, 7),
        ("undefined-concept", {"concept": ":Z:", "markdown": "body :Z:", "chain_modules": ["main"]},
         {"file": "main.plain", "section": "functional specs", "func_id": "f"}, 11),
    ]


def test_imported_item_checked_in_chain_once(tmp_path):
    _w(tmp_path, "lib.plain", "***implementation reqs***\n\n- uses :Q:\n")
    _w(tmp_path, "base.plain", "---\nimport: lib\n---\n" + _IMPL + _FUNC)
    _w(tmp_path, "main.plain", "---\nrequires: base\nimport: lib\n---\n" + _IMPL + _FUNC)
    r = _read(tmp_path)
    got = [(f.fields["chain_modules"], f.about) for f in r.findings if f.name == "undefined-concept"]
    assert got == [(["base", "main"], {"file": "lib.plain", "section": "implementation reqs", "item": 1})]


def test_received_use(tmp_path):
    _w(tmp_path, "root.plain", "---\nexported_concepts:\n  - ':C:'\n---\n***definitions***\n\n- :C: c\n\n" + _IMPL + _FUNC)
    _w(tmp_path, "base.plain", "---\nrequires: root\nexported_concepts:\n  - ':B:'\n---\n***definitions***\n\n- :B: b uses :C:\n\n" + _IMPL + _FUNC)
    _w(tmp_path, "main.plain", "---\nrequires: base\n---\n" + _IMPL + _FUNC)
    r = _read(tmp_path)
    assert [(f.name, f.fields, f.about) for f in r.findings] == [
        ("definition-from-requires-uses-concept-not-required",
         {"concepts": [":C:"], "definitions": ["- :B: b uses :C:"], "homes": ["root"]},
         {"file": "main.plain"})
    ]
    # seen when received too
    _w(tmp_path, "root.plain", "---\nexported_concepts:\n  - ':C:'\n---\n***definitions***\n\n- :C: c\n\n" + _IMPL + _FUNC)
    _w(tmp_path, "base.plain", "---\nrequires: root\nexported_concepts:\n  - ':B:'\n---\n***definitions***\n\n- :B: b\n\n" + _IMPL + _FUNC)
    assert _read(tmp_path).findings == []
