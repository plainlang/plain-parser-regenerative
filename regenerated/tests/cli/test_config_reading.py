# conformance tests of cli:config-reading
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


def check_two_modules(tmp_path, config):
    put(tmp_path, "proj/main.plain", MAIN_REQ)
    put(tmp_path, "lib/base.plain", BASE)
    put(tmp_path, "proj/config.yaml", config)
    code, out, err = run(tmp_path, "parse", "proj/main.plain")
    assert code == 0, (code, out, err)
    assert err == "", err
    doc = json.loads(out)
    assert sorted(m["module"] for m in doc["modules"]) == ["base", "main"], out


# conformance scenario other-keys-ignored of cli:config-reading
def test_other_keys_ignored(tmp_path):
    check_two_modules(tmp_path, "template_dir: ../lib\nbuild-folder: out\n")


# conformance scenario empty-config of cli:config-reading
def test_empty_config(tmp_path):
    put(tmp_path, "main.plain", WF)
    put(tmp_path, "config.yaml", "")
    code, out, err = run(tmp_path, "parse", "main.plain")
    assert code == 0, (code, out, err)
    assert err == "", err
    doc = json.loads(out)
    assert [m["module"] for m in doc["modules"]] == ["main"], out


# conformance scenario underscore-spelling-wins of cli:config-reading
def test_underscore_spelling_wins(tmp_path):
    check_two_modules(tmp_path, "template_dir: ../lib\ntemplate-dir: ../nowhere\n")


# conformance scenario absent-underscore-value-reads-hyphen of cli:config-reading
def test_absent_underscore_value_reads_hyphen(tmp_path):
    check_two_modules(tmp_path, 'template_dir: ""\ntemplate-dir: ../lib\n')
