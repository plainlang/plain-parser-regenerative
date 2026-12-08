# conformance tests of cli:template-dir-option
import json
import subprocess
import sys

CODE = "import sys; from plain_parser.cli import main; sys.exit(main(sys.argv[1:]))"

MAIN = """---
requires:
  - base
---
***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""

BASE = """***implementation reqs***

- :Implementation: follows the base rule.

***functional specs***

# base-step
:Implementation: does the base step.
"""


def setup(tmp_path):
    (tmp_path / "proj").mkdir()
    (tmp_path / "lib").mkdir()
    (tmp_path / "proj" / "main.plain").write_text(MAIN)
    (tmp_path / "lib" / "base.plain").write_text(BASE)


def run(tmp_path, *args):
    p = subprocess.run(
        [sys.executable, "-c", CODE, "parse", "proj/main.plain", *args],
        cwd=tmp_path,
        capture_output=True,
    )
    return p.returncode, p.stdout.decode(), p.stderr.decode()


def check_success(r):
    code, out, err = r
    assert code == 0, r
    assert err == "", err
    doc = json.loads(out)
    assert [m["module"] for m in doc["modules"]] == ["base", "main"], doc


# conformance scenario relative-template-dir-option of cli:template-dir-option
def test_relative_template_dir_option(tmp_path):
    setup(tmp_path)
    check_success(run(tmp_path, "--template-dir", "lib"))


# conformance scenario template-dir-option-wins of cli:template-dir-option
def test_template_dir_option_wins(tmp_path):
    setup(tmp_path)
    (tmp_path / "empty").mkdir()
    (tmp_path / "proj" / "config.yaml").write_text("template_dir: ../lib\n")
    code, out, err = run(tmp_path, "--template-dir", "empty")
    assert code == 1, (code, out, err)
    doc = json.loads(out)
    assert len(doc["findings"]) == 1, doc
    f = doc["findings"][0]
    assert f["name"] == "module-not-found", f
    assert f["fields"] == {"module": "base"}, f

    check_success(run(tmp_path, "--template-dir", ""))

    (tmp_path / "proj" / "config.yaml").write_text("template_dir: []\n")
    code, out, err = run(tmp_path)
    assert code == 2, (code, out, err)
    assert err.rstrip("\n").endswith("[config-file-not-readable]"), err
