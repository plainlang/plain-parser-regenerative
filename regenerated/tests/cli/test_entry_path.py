# conformance tests of cli:entry-path
import json
import subprocess
import sys

CODE = "import sys; from plain_parser.cli import main; sys.exit(main(sys.argv[1:]))"

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


def run(cwd, *args):
    p = subprocess.run(
        [sys.executable, "-c", CODE, "parse", *args], cwd=cwd, capture_output=True
    )
    return p.returncode, p.stdout.decode(), p.stderr.decode()


def put(root, rel, text):
    f = root / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)


# conformance scenario relative-entry-path of cli:entry-path
def test_relative_entry_path(tmp_path):
    put(tmp_path, "proj/main.plain", WF.replace("entry point.", "entry point, see [the notes](notes.md)."))
    put(tmp_path, "proj/notes.md", "Notes.\n")
    put(tmp_path, "other/readme.md", "Readme.\n")
    code, out, err = run(tmp_path / "other", "../proj/main.plain")
    assert code == 0, (code, out, err)
    assert err == ""
    doc = json.loads(out)
    assert [m["module"] for m in doc["modules"]] == ["main"], doc
    assert doc["resources"] == {"notes.md": "notes.md"}, doc


# conformance scenario entry-not-looked-up-in-template-dir of cli:entry-path
def test_entry_not_looked_up_in_template_dir(tmp_path):
    put(tmp_path, "tpl/only.plain", WF)
    put(tmp_path, "proj/readme.md", "Readme.\n")
    code, out, err = run(tmp_path, "proj/only.plain", "--template-dir", "tpl")
    assert code == 1, (code, out, err)
    doc = json.loads(out)
    got = [(f["name"], f["fields"], f["about"]["file"]) for f in doc["findings"]]
    assert got == [("module-not-found", {"module": "proj/only.plain"}, "only.plain")], doc


# conformance scenario config-name-option of cli:entry-path
def test_config_name_option(tmp_path):
    main = "---\nrequires:\n  - base\n---\n" + WF
    base = WF.replace("is built from this module alone", "follows the base rule").replace(
        "entry-point", "base-step"
    ).replace("has an entry point", "does the base step")
    put(tmp_path, "proj/main.plain", main)
    put(tmp_path, "lib/base.plain", base)
    put(tmp_path, "proj/conf/other.yaml", "template-dir: ../../lib\n")
    code, out, err = run(tmp_path, "proj/main.plain", "--config-name", "conf/other.yaml")
    assert code == 0, (code, out, err)
    doc = json.loads(out)
    assert [m["module"] for m in doc["modules"]] == ["base", "main"], doc
    code, out, err = run(tmp_path, "proj/main.plain")
    assert code == 1, (code, out, err)
    doc = json.loads(out)
    got = [(f["name"], f["fields"]) for f in doc["findings"]]
    assert got == [("module-not-found", {"module": "base"})], doc
