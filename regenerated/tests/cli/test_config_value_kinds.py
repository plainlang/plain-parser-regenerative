# conformance tests of cli:config-value-kinds
import subprocess
import sys

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""

CODE = "import sys; from plain_parser.cli import main; sys.exit(main(sys.argv[1:]))"


def run(tmp_path, config):
    (tmp_path / "main.plain").write_text(WF)
    (tmp_path / "config.yaml").write_text(config)
    p = subprocess.run(
        [sys.executable, "-c", CODE, "parse", "main.plain"],
        cwd=tmp_path,
        capture_output=True,
    )
    return p.returncode, p.stdout.decode(), p.stderr.decode()


# conformance scenario template-dir-list of cli:config-value-kinds
def test_template_dir_list(tmp_path):
    code, out, err = run(tmp_path, "template-dir: []\n")
    assert code == 2, (code, out, err)
    assert err.rstrip("\n").endswith("[config-file-not-readable]"), err
    assert out == "", out


# conformance scenario tests-folder-empty-item of cli:config-value-kinds
def test_tests_folder_empty_item(tmp_path):
    code, out, err = run(tmp_path, 'tests-folder:\n  - tests\n  - ""\n')
    assert code == 2, (code, out, err)
    assert err.rstrip("\n").endswith("[config-file-not-readable]"), err
