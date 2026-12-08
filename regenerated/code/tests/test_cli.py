import json
import os
import shutil

from plain_parser.cli import main

WELL = os.path.join(os.path.dirname(__file__), "data", "well-formed.plain")


def test_check_ok(capsys, tmp_path):
    f = tmp_path / "main.plain"
    shutil.copy(WELL, f)
    assert main(["check", str(f)]) == 0
    assert capsys.readouterr().out == f"{f}: OK\n"


def test_parse_success(capsys, tmp_path):
    f = tmp_path / "main.plain"
    shutil.copy(WELL, f)
    assert main(["parse", str(f)]) == 0
    out = capsys.readouterr()
    doc = json.loads(out.out)
    assert out.err == ""
    assert doc["format_version"] == 3
    assert doc["modules"][0]["module"] == "main"
    assert doc["resources"] == {} and doc["test_plain_files"] == {}


def test_parse_findings(capsys, tmp_path):
    f = tmp_path / "main.plain"
    f.write_text("")
    assert main(["parse", str(f)]) == 1
    out = capsys.readouterr()
    doc = json.loads(out.out)
    assert doc["findings"] and out.err == ""


def test_usage_errors(capsys):
    for argv in ([], ["bogus", "x"], ["parse"], ["check", "x", "--nope"]):
        assert main(argv) == 2
        out = capsys.readouterr()
        assert out.out == "" and out.err


def _setup(tmp_path):
    d = tmp_path / "s"
    d.mkdir()
    shutil.copy(WELL, d / "main.plain")
    return d


def test_config_in_two_places(capsys, tmp_path, monkeypatch):
    d = _setup(tmp_path)
    w = tmp_path / "w"
    w.mkdir()
    (d / "config.yaml").write_text("")
    (w / "config.yaml").write_text("")
    monkeypatch.chdir(w)
    assert main(["check", str(d / "main.plain")]) == 2
    assert "[config-file-in-two-places]" in capsys.readouterr().err


def test_config_same_dir_and_none(capsys, tmp_path, monkeypatch):
    d = _setup(tmp_path)
    monkeypatch.chdir(d)
    assert main(["check", "main.plain"]) == 0
    (d / "config.yaml").write_text("template-dir:\n")
    assert main(["check", "main.plain"]) == 0


def test_config_template_dir_and_spelling(capsys, tmp_path, monkeypatch):
    d = _setup(tmp_path)
    t = tmp_path / "t"
    t.mkdir()
    (t / "lib.plain").write_text("***definitions***\n")
    (d / "main.plain").write_text(
        "---\nimport: lib\n---\n" + (d / "main.plain").read_text()
    )
    monkeypatch.chdir(tmp_path)
    assert main(["check", str(d / "main.plain")]) == 1
    capsys.readouterr()
    (d / "config.yaml").write_text(f"template_dir: ''\ntemplate-dir: {t}\n")
    assert main(["check", str(d / "main.plain")]) == 0
    (d / "config.yaml").write_text(f"template_dir: {t}\ntemplate-dir: /nope\n")
    assert main(["check", str(d / "main.plain")]) == 0


def test_config_unreadable(capsys, tmp_path, monkeypatch):
    d = _setup(tmp_path)
    monkeypatch.chdir(tmp_path)
    for text in ("- a\n", "a: [\n", "a: 1\na: 2\n"):
        (d / "config.yaml").write_text(text)
        assert main(["check", str(d / "nomod.plain")]) == 2
        assert "[config-file-not-readable]" in capsys.readouterr().err
    (d / "config.yaml").write_bytes(b"\xff\xfe")
    assert main(["check", str(d / "main.plain")]) == 2


def test_config_value_kinds(capsys, tmp_path, monkeypatch):
    d = _setup(tmp_path)
    monkeypatch.chdir(tmp_path)
    for text in ("template-dir: [a]\n", "tests-folder: 5\n", "tests-folder: [a, '']\n",
                 "conformance-tests-script: {a: b}\n", "tests-folder: {a: b}\n"):
        (d / "config.yaml").write_text(text)
        assert main(["check", str(d / "main.plain")]) == 2
        assert "[config-file-not-readable]" in capsys.readouterr().err
    (d / "config.yaml").write_text("tests-folder: [a, b]\n")
    assert main(["check", str(d / "main.plain")]) == 0


def test_tests_folder_option(capsys, tmp_path, monkeypatch):
    d = _setup(tmp_path)
    monkeypatch.chdir(tmp_path)
    t1 = d / "t1"
    t1.mkdir()
    (t1 / "a.plain").write_text(
        "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n# x\nHi.\n\n***acceptance tests***\n"
    )
    (d / "config.yaml").write_text("tests-folder: [nowhere]\n")
    f = str(d / "main.plain")
    assert main(["parse", f, "--tests-folder", str(t1), "--tests-folder", ""]) == 0
    assert json.loads(capsys.readouterr().out)["test_plain_files"]
    assert main(["parse", f, "--tests-folder", ""]) == 0
    assert json.loads(capsys.readouterr().out)["test_plain_files"] == {}
    (d / "config.yaml").write_text(f"tests-folder:\n  - {t1}\n")
    assert main(["parse", f]) == 0
    assert json.loads(capsys.readouterr().out)["test_plain_files"]
    assert main(["parse", f, "--tests-folder", str(tmp_path / "none")]) == 0
    assert json.loads(capsys.readouterr().out)["test_plain_files"] == {}


def test_conformance_script_needs_folder(tmp_path, capsys):
    (tmp_path / "config.yaml").write_text("conformance-tests-script: run.sh\n")
    assert main(["check", str(tmp_path / "nope.plain")]) == 2
    assert "[conformance-script-without-tests-folder]" in capsys.readouterr().err


def test_entry_path_missing_file(tmp_path, capsys):
    other = tmp_path / "t"
    other.mkdir()
    (other / "a.plain").write_text("x")
    rc = main(["parse", str(tmp_path / "sub" / ".." / "a.plain"), "--template-dir", str(other)])
    assert rc == 1
    assert "module-not-found" in capsys.readouterr().out


def test_check_findings_to_stderr(capsys, tmp_path, monkeypatch):
    (tmp_path / "main.plain").write_text("")
    monkeypatch.chdir(tmp_path)
    assert main(["check", "./sub/../main.plain"]) == 1
    out = capsys.readouterr()
    assert out.out == ""
    assert out.err.startswith("main.plain: ")
    assert main(["check", "nothere.plain"]) == 1
    assert capsys.readouterr().err.startswith("nothere.plain: Module does not exist")


def test_output_closed_pipe(tmp_path, monkeypatch):
    import subprocess
    import sys

    f = tmp_path / "main.plain"
    shutil.copy(WELL, f)
    code = (
        "import os,sys;r,w=os.pipe();os.close(r);os.dup2(w,1);"
        "from plain_parser.cli import main;sys.exit(main(['check',%r]))" % str(f)
    )
    p = subprocess.run([sys.executable, "-c", code], capture_output=True)
    assert p.returncode == 0 and p.stderr == b""
