# conformance tests of cli:check-ok
# conformance tests of cli:parse-command
# conformance tests of cli:usage-errors
import json
import subprocess
import sys

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""

CODE = "import sys; from plain_parser.cli import main; sys.exit(main(sys.argv[1:]))"


def run(tmp_path, *args):
    p = subprocess.run([sys.executable, "-c", CODE, *args], cwd=tmp_path, capture_output=True)
    return p.returncode, p.stdout.decode(), p.stderr.decode()


def write(tmp_path, text=WF):
    (tmp_path / "main.plain").write_text(text)


# conformance scenario ok-line of cli:check-ok
def test_ok_line(tmp_path):
    write(tmp_path)
    code, out, err = run(tmp_path, "check", "./main.plain")
    assert (code, out, err) == (0, "./main.plain: OK\n", ""), (code, out, err)


# conformance scenario success-document of cli:parse-command
def test_success_document(tmp_path):
    write(tmp_path)
    code, out, err = run(tmp_path, "parse", "main.plain")
    assert code == 0 and err == "", (code, err)
    doc = json.loads(out)
    assert doc["format_version"] == 3, doc
    assert len(doc["modules"]) == 1 and doc["modules"][0]["module"] == "main", doc
    assert "tree" in doc["modules"][0], doc
    assert doc["resources"] == {}, doc
    assert doc["test_plain_files"] == {}, doc


# conformance scenario binary-file-beside-entry-not-read of cli:parse-command
def test_binary_file_beside_entry_not_read(tmp_path):
    write(tmp_path, WF.replace(
        "built from this module alone.\n",
        "built from this module alone.\n\n- :Implementation: shows [the logo](logo.dat).\n", 1))
    (tmp_path / "logo.dat").write_bytes(bytes.fromhex("89504E47FFFE0001"))
    code, out, err = run(tmp_path, "parse", "main.plain")
    assert code == 0, (code, out, err)
    doc = json.loads(out)
    assert doc["resources"] == {"logo.dat": "logo.dat"}, doc


# conformance scenario error-document of cli:parse-command
def test_error_document(tmp_path):
    write(tmp_path, "---\nrequires:\n  - base\n---\n" + WF)
    code, out, err = run(tmp_path, "parse", "main.plain")
    assert code == 1 and err == "", (code, err)
    doc = json.loads(out)
    assert doc["format_version"] == 3, doc
    f = doc["findings"]
    assert len(f) == 1, f
    assert f[0]["name"] == "module-not-found", f
    assert f[0]["fields"] == {"module": "base"}, f
    assert f[0]["about"] == {"file": "main.plain"}, f


# conformance scenario unknown-option of cli:usage-errors
def test_unknown_option(tmp_path):
    code, out, err = run(tmp_path, "check", "missing.plain", "--bogus")
    assert code == 2 and out == "" and "--bogus" in err, (code, out, err)


# conformance scenario no-command of cli:usage-errors
def test_no_command(tmp_path):
    code, out, err = run(tmp_path)
    assert code == 2 and out == "" and "command" in err, (code, out, err)


# conformance scenario unknown-command of cli:usage-errors
def test_unknown_command(tmp_path):
    write(tmp_path)
    code, out, err = run(tmp_path, "frob", "main.plain")
    assert code == 2 and "frob" in err, (code, out, err)


# conformance scenario no-file-argument of cli:usage-errors
def test_no_file_argument(tmp_path):
    code, out, err = run(tmp_path, "parse")
    assert code == 2 and "file" in err, (code, out, err)
