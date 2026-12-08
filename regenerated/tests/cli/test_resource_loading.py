# conformance tests of project:resource-loading
import builtins
import os

from plain_parser import read_project

IMPL = "***implementation reqs***\n\n- :Implementation: "
FS = "\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def _main(tail="is built from this module alone"):
    return IMPL + tail + ".\n" + FS


def _run(tmp_path, files, load=True, tests=False):
    for name, data in files.items():
        p = tmp_path / name
        if isinstance(data, bytes):
            p.write_bytes(data)
        else:
            p.write_text(data, encoding="utf-8")
    return read_project(
        str(tmp_path / "main.plain"),
        [str(tmp_path)],
        [str(tmp_path / "tests")] if tests else [],
        False,
        load,
    )


def _f(res):
    out = []
    for f in res.findings:
        fields = {k: v for k, v in f.fields.items()}
        out.append((f.name, fields, f.about))
    return sorted(out, key=repr)


def _exp(items):
    return sorted(items, key=repr)


# conformance scenario utf8-file-loads of project:resource-loading
def test_utf8_file_loads(tmp_path):
    res = _run(
        tmp_path,
        {"main.plain": _main("is built from this module alone, see [notes](notes.md)"),
         "notes.md": "Café notes.\n"},
        tests=True,
    )
    assert res.findings == [], res.findings
    assert res.modules is not None and [m["name"] for m in res.modules] == ["main"]
    assert res.test_files == [], res.test_files
    assert res.resources == {"notes.md": {"path": "notes.md", "text": "Café notes.\n"}}, res.resources


# conformance scenario prefixed-run-below-limit-loads of project:resource-loading
def test_prefixed_run_below_limit_loads(tmp_path):
    res = _run(
        tmp_path,
        {"main.plain": _main("is built from this module alone, see [small](small.md)"),
         "small.md": "data:image/png;base64," + "A" * 8180},
        tests=True,
    )
    assert res.findings == [], res.findings
    assert [m["name"] for m in res.modules] == ["main"]
    assert res.test_files == []
    assert list(res.resources) == ["small.md"], res.resources
    assert res.resources["small.md"]["path"] == "small.md"


# conformance scenario loading-off-skips-bad-file of project:resource-loading
def test_loading_off_skips_bad_file(tmp_path):
    res = _run(
        tmp_path,
        {"main.plain": _main("is built from this module alone, see [notes](notes.md)"),
         "notes.md": "Café notes.".encode("latin-1")},
        load=False,
        tests=True,
    )
    assert res.findings == [], res.findings
    assert [m["name"] for m in res.modules] == ["main"]
    assert res.test_files == []
    assert res.resources == {"notes.md": {"path": "notes.md"}}, res.resources


# conformance scenario blob-length-counts-prefix-and-padding of project:resource-loading
def test_blob_length_counts_prefix_and_padding(tmp_path):
    blob = "data:image/png;base64," + "A" * 8192 + "== " + "B" * 9000
    res = _run(
        tmp_path,
        {"main.plain": _main("is built from this module alone, see [logo](logo.md)"),
         "logo.md": blob},
    )
    exp = [
        ("base64-data-in-linked-file", {"target": "logo.md", "length": 8216}, {"file": "logo.md"}),
        ("base64-data-in-linked-file", {"target": "logo.md", "length": 9000}, {"file": "logo.md"}),
    ]
    assert _f(res) == _exp(exp), _f(res)


# conformance scenario file-gone-when-read of project:resource-loading
def test_file_gone_when_read(tmp_path, monkeypatch):
    (tmp_path / "main.plain").write_text(
        _main("is built from this module alone, see [notes](notes.md)"), encoding="utf-8"
    )
    (tmp_path / "notes.md").write_text("Notes.\n", encoding="utf-8")
    real_open = builtins.open

    def fake_open(file, *a, **k):
        try:
            name = os.fspath(file)
        except TypeError:
            name = None
        if isinstance(name, str) and name.endswith("notes.md") and os.path.exists(name):
            os.remove(name)
        return real_open(file, *a, **k)

    monkeypatch.setattr(builtins, "open", fake_open)
    res = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, True)
    monkeypatch.undo()
    exp = [("linked-file-no-longer-there", {"target": "notes.md"}, {"file": "notes.md"})]
    assert _f(res) == exp, _f(res)


# conformance scenario placed-in-linked-file of project:resource-loading
def test_placed_in_linked_file(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nrequires:\n  - base\n---\n"
            + _main("is built from this module alone, see [cafe](cafe.md)"),
            "base.plain": IMPL
            + "follows the base rule, see [cafe](cafe.md).\n"
            + "\n***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
            "cafe.md": "Café notes.".encode("latin-1"),
        },
    )
    exp = [("linked-file-not-text", {"target": "cafe.md"}, {"file": "cafe.md"})]
    assert _f(res) == exp, _f(res)


# conformance scenario every-bad-file of project:resource-loading
def test_every_bad_file(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": IMPL
            + "is built from this module alone, see [zeta](a.md) and [alpha](b.md).\n"
            + "- See [notes](c.md) and [notes](d.md).\n"
            + FS,
            "a.md": "Café notes.".encode("latin-1"),
            "b.md": "A" * 8192,
            "c.md": "C.\n",
            "d.md": "D.\n",
        },
    )
    exp = [
        ("linked-file-not-text", {"target": "a.md"}, {"file": "a.md"}),
        ("base64-data-in-linked-file", {"target": "b.md", "length": 8192}, {"file": "b.md"}),
        ("same-link-text-for-two-files", {"text": "notes", "target": "c.md"}, {"file": "main.plain"}),
        ("same-link-text-for-two-files", {"text": "notes", "target": "d.md"}, {"file": "main.plain"}),
    ]
    assert _f(res) == _exp(exp), _f(res)


# conformance scenario link-in-file-imported-without-tree of project:resource-loading
def test_link_in_file_imported_without_tree(tmp_path):
    res = _run(
        tmp_path,
        {
            "main.plain": "---\nimport:\n  - common\n---\n"
            + IMPL
            + "is built from this module alone.\n\nStray paragraph.\n"
            + FS,
            "common.plain": IMPL
            + "follows the common rule, see [notes](notes.md).\n"
            + "- :Implementation: keeps [the data](data.md) beside it.\n",
            "data.md": "A" * 8192,
        },
    )
    sec = "implementation reqs"
    exp = [
        ("text-outside-functional-specs", {"raw": "Stray paragraph."},
         {"file": "main.plain", "section": sec}),
        ("link-target-not-found", {"target": "notes.md", "directories": [str(tmp_path)]},
         {"file": "common.plain", "section": sec, "item": 1}),
        ("base64-data-in-linked-file", {"target": "data.md", "length": 8192}, {"file": "data.md"}),
    ]
    assert _f(res) == _exp(exp), _f(res)
