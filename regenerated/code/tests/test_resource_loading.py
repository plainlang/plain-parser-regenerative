from plain_parser import read_project

MOD = "***implementation reqs***\n\n- r\n\n***functional specs***\n\n# f\nsee [a](notes.md)\n"
TEST = (
    "---\nmodule: main\nfunc_id: f\n---\n\n***conformance tests***\n\n# s1\n"
    "Intro\n\nsee [b]({t})\n\n***acceptance tests***\n"
)


def _proj(tmp_path, data, load=True):
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "main.plain").write_text(MOD)
    (tmp_path / "app" / "notes.md").write_bytes(data)
    return read_project("main.plain", [str(tmp_path / "app")], [], False, load)


def test_text_loaded(tmp_path):
    r = _proj(tmp_path, b"hello")
    assert r.findings == []
    assert r.resources == {"notes.md": {"path": "notes.md", "text": "hello"}}


def test_not_loaded_when_off(tmp_path):
    r = _proj(tmp_path, b"\xff\xfe", load=False)
    assert r.findings == []
    assert r.resources == {"notes.md": {"path": "notes.md"}}


def test_not_text(tmp_path):
    r = _proj(tmp_path, "\u00e9".encode("latin-1"))
    [f] = r.findings
    assert (f.name, f.fields, f.about) == (
        "linked-file-not-text", {"target": "notes.md"}, {"file": "notes.md"})
    assert "text" not in r.resources["notes.md"]


def test_base64(tmp_path):
    blob = "A" * 8192
    r = _proj(tmp_path, f"x {blob} y {blob}".encode())
    assert [(f.name, f.fields["length"]) for f in r.findings] == [
        ("base64-data-in-linked-file", 8192)] * 2


def test_gone_file(tmp_path):
    from plain_parser import _load_linked

    found = []
    res = {"notes.md": {"path": "notes.md"}}
    _load_linked(str(tmp_path), res, found)
    assert [f.name for f in found] == ["linked-file-no-longer-there"]


def test_scenario_links(tmp_path):
    name = ".".join(["", "", ""]) + "/tests/t.plain"
    cases = {
        "/abs": "link-not-relative",
        "gone.md": "link-target-not-found",
        "x.plain": "link-to-plain-file",
    }
    (tmp_path / "tests").mkdir()
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "main.plain").write_text(MOD)
    (tmp_path / "app" / "notes.md").write_text("n")
    for target, expected in cases.items():
        (tmp_path / "tests" / "t.plain").write_text(TEST.format(t=target))
        r = read_project(
            "main.plain", [str(tmp_path / "app")], [str(tmp_path / "tests")], False, False)
        [f] = r.findings
        assert f.name == expected
        assert f.about == {"file": name, "section": "conformance tests", "scenario_id": "s1"}
        assert f.fields["scenario_id"] == "s1" and f.fields["file"] == name
        assert f.line == 11
        assert f"in test plain file '{name}', scenario `s1`" in f.message
