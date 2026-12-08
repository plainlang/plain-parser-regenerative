# conformance tests of cli:config-lookup
import json
import subprocess
import sys

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""
MAIN_REQ = "---\nrequires:\n  - base\n---\n" + WF
BASE = """***implementation reqs***

- :Implementation: follows the base rule.

***functional specs***

# base-step
:Implementation: does the base step.
"""

CODE = "import sys; from plain_parser.cli import main; sys.exit(main(sys.argv[1:]))"


def run(cwd, *args):
    p = subprocess.run([sys.executable, "-c", CODE, *args], cwd=cwd, capture_output=True)
    return p.returncode, p.stdout.decode(), p.stderr.decode()


def put(root, rel, text):
    f = root / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)


def names(out):
    doc = json.loads(out)
    return [m["module"] for m in doc["modules"]]


def setup(tmp_path):
    put(tmp_path, "proj/main.plain", MAIN_REQ)
    put(tmp_path, "lib/base.plain", BASE)


# conformance scenario template-dir-from-config of cli:config-lookup
def test_template_dir_from_config(tmp_path):
    setup(tmp_path)
    put(tmp_path, "proj/config.yaml", "template-dir: ../lib\n")
    code, out, err = run(tmp_path, "parse", "proj/main.plain")
    assert code == 0, (code, out, err)
    assert sorted(names(out)) == ["base", "main"], out


# conformance scenario config-in-working-directory of cli:config-lookup
def test_config_in_working_directory(tmp_path):
    setup(tmp_path)
    put(tmp_path, "config.yaml", "template-dir: lib\n")
    code, out, err = run(tmp_path, "parse", "proj/main.plain")
    assert code == 0, (code, out, err)
    assert sorted(names(out)) == ["base", "main"], out


# conformance scenario entry-directory-is-working-directory of cli:config-lookup
def test_entry_directory_is_working_directory(tmp_path):
    setup(tmp_path)
    put(tmp_path, "proj/config.yaml", "template-dir: ../lib\n")
    code, out, err = run(tmp_path / "proj", "parse", "main.plain")
    assert code == 0, (code, out, err)
    assert sorted(names(out)) == ["base", "main"], out


# conformance scenario missing-config-not-an-error of cli:config-lookup
def test_missing_config_not_an_error(tmp_path):
    put(tmp_path, "main.plain", WF)
    code, out, err = run(tmp_path, "parse", "main.plain", "--config-name", "other.yaml")
    assert code == 0 and err == "", (code, out, err)


# conformance scenario config-in-both-places of cli:config-lookup
def test_config_in_both_places(tmp_path):
    setup(tmp_path)
    put(tmp_path, "proj/config.yaml", "template-dir: ../lib\n")
    put(tmp_path, "config.yaml", "{}\n")
    code, out, err = run(tmp_path, "parse", "proj/main.plain")
    assert code == 2 and out == "", (code, out, err)
    assert err.rstrip().endswith("[config-file-in-two-places]"), err
    assert "proj" in err and str(tmp_path) in err, err


# acceptance scenario both-places-before-entry of cli:config-lookup
def test_both_places_before_entry(tmp_path):
    (tmp_path / "proj").mkdir()
    put(tmp_path, "proj/config.yaml", "template-dir: ../lib\n")
    put(tmp_path, "config.yaml", "{}\n")
    code, out, err = run(tmp_path, "parse", "proj/missing.plain")
    assert code == 2 and out == "", (code, out, err)
    assert err.rstrip().endswith("[config-file-in-two-places]"), err
