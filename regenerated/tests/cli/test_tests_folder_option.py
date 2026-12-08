# conformance tests of cli:tests-folder-option
import json
import subprocess
import sys

CODE = "import sys; from plain_parser.cli import main; sys.exit(main(sys.argv[1:]))"

MAIN = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


def tf(sid, text):
    return f"""---
module: main
func_id: entry-point
---

***conformance tests***

# {sid}
{text}

***acceptance tests***
"""


def put(tmp_path, name, text):
    p = tmp_path / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def run(tmp_path, files, args, config=None):
    put(tmp_path, "main.plain", MAIN)
    for n, t in files.items():
        put(tmp_path, n, t)
    if config is not None:
        put(tmp_path, "config.yaml", config)
    p = subprocess.run(
        [sys.executable, "-c", CODE, "parse", "main.plain", *args],
        cwd=tmp_path,
        capture_output=True,
    )
    out, err = p.stdout.decode(), p.stderr.decode()
    assert p.returncode == 0, (p.returncode, out, err)
    assert err == "", err
    return json.loads(out)


def scenarios(doc):
    fs = doc["modules"][-1]["tree"]["functional specs"]
    (e,) = [f for f in fs if f["id"] == "entry-point"]
    return e["conformance_tests"]


T1 = {"tests/main/entry-point.plain": tf("runs", "It runs.")}
T2 = {"more/second.plain": tf("again", "It runs again.")}


# conformance scenario folder-option of cli:tests-folder-option
def test_folder_option(tmp_path):
    doc = run(tmp_path, T1, ["--tests-folder", "tests"])
    assert doc["test_plain_files"] == {
        "tests/main/entry-point.plain": {"module": "main", "func_id": "entry-point"}
    }, doc
    sc = scenarios(doc)
    assert len(sc) == 1 and sc[0]["id"] == "runs", sc
    assert set(sc[0]) == {"id", "text", "linked_resources"}, sc


# conformance scenario no-folder-reads-none of cli:tests-folder-option
def test_no_folder_reads_none(tmp_path):
    doc = run(tmp_path, T1, [])
    assert doc["test_plain_files"] == {}, doc
    assert scenarios(doc) == [], doc


# conformance scenario folder-from-config of cli:tests-folder-option
def test_folder_from_config(tmp_path):
    doc = run(tmp_path, T1, [], config="tests-folder: tests\n")
    assert list(doc["test_plain_files"]) == ["tests/main/entry-point.plain"], doc


# conformance scenario folder-list-from-config of cli:tests-folder-option
def test_folder_list_from_config(tmp_path):
    doc = run(tmp_path, {**T1, **T2}, [], config="tests-folder:\n  - tests\n  - more\n")
    assert [s["id"] for s in scenarios(doc)] == ["runs", "again"], doc


# conformance scenario repeated-option of cli:tests-folder-option
def test_repeated_option(tmp_path):
    doc = run(tmp_path, {**T1, **T2}, ["--tests-folder", "more", "--tests-folder", "tests"])
    assert [s["id"] for s in scenarios(doc)] == ["again", "runs"], doc


# conformance scenario option-replaces-config of cli:tests-folder-option
def test_option_replaces_config(tmp_path):
    files = {**T1, "other/x.plain": tf("elsewhere", "It runs elsewhere.")}
    doc = run(tmp_path, files, ["--tests-folder", "tests"], config="tests-folder: other\n")
    assert list(doc["test_plain_files"]) == ["tests/main/entry-point.plain"], doc


# conformance scenario empty-option-not-given of cli:tests-folder-option
def test_empty_option_not_given(tmp_path):
    doc = run(tmp_path, T1, ["--tests-folder", ""])
    assert doc["test_plain_files"] == {}, doc
    assert scenarios(doc) == [], doc
