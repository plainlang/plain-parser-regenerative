# conformance tests of cli:config-read-errors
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


def put(root, rel, data):
    f = root / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        data = data.encode()
    f.write_bytes(data)


def expect_usage_error(res, empty_out=True):
    code, out, err = res
    assert code == 2, (code, out, err)
    assert err.rstrip("\n").endswith("[config-file-not-readable]"), err
    if empty_out:
        assert out == "", out


def project(tmp_path, config):
    put(tmp_path, "proj/main.plain", MAIN_REQ)
    put(tmp_path, "lib/base.plain", BASE)
    put(tmp_path, "proj/config.yaml", config)
    return run(tmp_path, "parse", "proj/main.plain")


# conformance scenario config-not-yaml of cli:config-read-errors
def test_config_not_yaml(tmp_path):
    expect_usage_error(project(tmp_path, "a: [\n"))


# conformance scenario config-not-mapping of cli:config-read-errors
def test_config_not_mapping(tmp_path):
    expect_usage_error(project(tmp_path, "- a\n- b\n"), empty_out=False)


# conformance scenario config-not-utf8 of cli:config-read-errors
def test_config_not_utf8(tmp_path):
    expect_usage_error(project(tmp_path, b"template-dir: \xff\n"))


# conformance scenario duplicate-key of cli:config-read-errors
def test_duplicate_key(tmp_path):
    put(tmp_path, "main.plain", WF)
    put(tmp_path, "config.yaml", "template-dir: lib\ntemplate-dir: other\n")
    expect_usage_error(run(tmp_path, "parse", "main.plain"), empty_out=False)


# acceptance scenario config-before-entry of cli:config-read-errors
def test_config_before_entry(tmp_path):
    put(tmp_path, "config.yaml", "a: [\n")
    expect_usage_error(run(tmp_path, "parse", "missing.plain"), empty_out=False)
