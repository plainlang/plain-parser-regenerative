# conformance tests of cli:conformance-script
import json
import subprocess
import sys

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""

TF = """---
module: main
func_id: entry-point
---

***conformance tests***

# runs
It runs.

***acceptance tests***
"""

CODE = "import sys; from plain_parser.cli import main; sys.exit(main(sys.argv[1:]))"


def run(tmp_path, args, files):
    for name, text in files.items():
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    p = subprocess.run(
        [sys.executable, "-c", CODE, *args], cwd=tmp_path, capture_output=True
    )
    return p.returncode, p.stdout.decode(), p.stderr.decode()


def usage_error(code, out, err):
    assert code == 2, (code, out, err)
    assert err.rstrip("\n").endswith("[conformance-script-without-tests-folder]"), err
    assert out == "", out


# conformance scenario script-with-test-files of cli:conformance-script
def test_script_with_test_files(tmp_path):
    code, out, err = run(
        tmp_path,
        ["parse", "main.plain"],
        {
            "main.plain": WF,
            "tests/main/entry-point.plain": TF,
            "config.yaml": "conformance-tests-script: run.sh\ntests-folder: tests\n",
        },
    )
    assert code == 0, (code, out, err)
    assert err == "", err
    doc = json.loads(out)
    assert doc["format_version"] == 3 and "findings" not in doc, out


# conformance scenario functionality-without-test-file of cli:conformance-script
def test_functionality_without_test_file(tmp_path):
    (tmp_path / "empty").mkdir()
    code, out, err = run(
        tmp_path,
        ["parse", "main.plain", "--tests-folder", "empty"],
        {"main.plain": WF, "config.yaml": "conformance-tests-script: run.sh\n"},
    )
    assert code == 1, (code, out, err)
    doc = json.loads(out)
    f = doc["findings"]
    assert len(f) == 1, f
    assert f[0]["name"] == "functionality-without-test-file", f
    assert f[0]["about"]["file"] == "main.plain", f
    assert f[0]["about"]["func_id"] == "entry-point", f
    assert f[0]["message"] == (
        "Functionality main:entry-point has no test plain file. Add one, by "
        "convention tests/main/entry-point.plain, with the add-test-scenarios skill."
    ), f


# conformance scenario script-without-tests-folder of cli:conformance-script
def test_script_without_tests_folder(tmp_path):
    usage_error(
        *run(
            tmp_path,
            ["parse", "main.plain"],
            {"main.plain": WF, "config.yaml": "conformance-tests-script: run.sh\n"},
        )
    )


# conformance scenario empty-tests-folder-is-none of cli:conformance-script
def test_empty_tests_folder_is_none(tmp_path):
    code, out, err = run(
        tmp_path,
        ["check", "main.plain"],
        {
            "main.plain": WF,
            "config.yaml": 'conformance-tests-script: run.sh\ntests-folder: ""\n',
        },
    )
    assert code == 2, (code, out, err)
    assert err.rstrip("\n").endswith("[conformance-script-without-tests-folder]"), err


# acceptance scenario script-without-tests-folder-before-entry of cli:conformance-script
def test_script_without_tests_folder_before_entry(tmp_path):
    code, out, err = run(
        tmp_path,
        ["parse", "missing.plain"],
        {"config.yaml": "conformance-tests-script: run.sh\n"},
    )
    assert code == 2, (code, out, err)
    assert err.rstrip("\n").endswith("[conformance-script-without-tests-folder]"), err
