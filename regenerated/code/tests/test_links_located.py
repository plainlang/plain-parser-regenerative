import os

from plain_parser import read_project

MOD = "***implementation reqs***\n\n- r\n\n***functional specs***\n\n# f\nsee {links}\n"


def _run(tmp_path, links, files=(), dirs=("app", "tpl")):
    for d in dirs:
        (tmp_path / d).mkdir(exist_ok=True)
    (tmp_path / "app" / "main.plain").write_text(MOD.format(links=links))
    for rel, data in files:
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(data)
    dl = [str(tmp_path / d) for d in dirs]
    return read_project("main.plain", dl, [], False, False), dl


def test_resource_paths_and_dedupe(tmp_path):
    r, _ = _run(tmp_path, "[a](notes.md) [a](notes.md) [c](own.md)",
                [("tpl/notes.md", "x"), ("app/own.md", "y")])
    assert r.findings == []
    assert r.resources == {"notes.md": {"path": "../tpl/notes.md"}, "own.md": {"path": "own.md"}}


def test_no_resources_when_none(tmp_path):
    r, _ = _run(tmp_path, "nothing")
    assert r.resources is None


def test_not_found_has_directories_and_line(tmp_path):
    r, dl = _run(tmp_path, "[a](gone.md)")
    f = r.findings[0]
    assert (f.name, f.fields, f.line) == (
        "link-target-not-found", {"target": "gone.md", "directories": dl}, 8)
    assert f.about["func_id"] == "f"


def test_directory_does_not_hide_file_and_folder_error(tmp_path):
    r, _ = _run(tmp_path, "[a](d) [b](e)",
                [("tpl/d", "file"), ("app/e/x.md", "z")])
    # d: directory? app/d absent; tpl/d is a file -> found. e only directories.
    names = [(f.name, f.fields["target"]) for f in r.findings]
    assert names == [("link-target-is-folder", "e")]
    assert r.findings[0].fields["path"] == os.path.realpath(tmp_path / "app" / "e")
    assert "d" in r.resources


def test_outside_project_folders(tmp_path):
    r, _ = _run(tmp_path, "[a](out.md)", [("elsewhere/o.md", "q")])
    os.symlink(tmp_path / "elsewhere" / "o.md", tmp_path / "tpl" / "out.md")
    r, _ = _run(tmp_path, "[a](out.md)")
    f = r.findings[0]
    assert f.name == "link-target-outside-project-folders"
    assert f.fields["path"] == os.path.realpath(tmp_path / "elsewhere" / "o.md")


def test_faulty_links_not_located(tmp_path):
    r, _ = _run(tmp_path, "[a](/abs.md) [b](x.plain) [c](./y.md)")
    assert sorted(f.name for f in r.findings) == [
        "link-not-relative", "link-target-path-not-simplified", "link-to-plain-file"]
    assert r.resources is None


def test_relative_path_cancels_dotdot(tmp_path):
    r, _ = _run(tmp_path, "[a](sub/n.md)", [("tpl/sub/n.md", "x")])
    assert r.resources == {"sub/n.md": {"path": "../tpl/sub/n.md"}}
