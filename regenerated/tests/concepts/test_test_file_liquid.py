# conformance tests of test-file:test-file-liquid
from plain_parser import read_test_file

P = "tests/main/entry-point.plain"
FRONT = "---\nmodule: main\nfunc_id: entry-point\n---\n"


def _run(tmp_path, text, files=None):
    for name, body in (files or {}).items():
        (tmp_path / name).write_text(body)
    res = read_test_file(P, text, [str(tmp_path)])
    return res, sorted(((f.name, f.fields, f.about) for f in res.findings), key=repr)


def _ids(scs):
    return None if scs is None else [s["id"] for s in scs]


# conformance scenario liquid-writes-scenarios of test-file:test-file-liquid
def test_liquid_writes_scenarios(tmp_path):
    text = FRONT + (
        "\n***conformance tests***\n\n{% for step in (1..2) %}\n# step-{{ step }}\n"
        "It runs step {{ step }}.\n{% endfor %}\n\n***acceptance tests***\n")
    res, found = _run(tmp_path, text)
    assert found == [], found
    assert _ids(res.conformance_tests) == ["step-1", "step-2"], res.conformance_tests


# conformance scenario include-from-entry-directory of test-file:test-file-liquid
def test_include_from_entry_directory(tmp_path):
    text = FRONT + '\n***conformance tests***\n\n{% include "steps.txt" %}\n\n***acceptance tests***\n'
    res, found = _run(tmp_path, text, {"steps.txt": "# runs\nIt runs every step.\n"})
    assert found == [], found
    assert _ids(res.conformance_tests) == ["runs"], res.conformance_tests


# conformance scenario raw-block-kept-literal of test-file:test-file-liquid
def test_raw_block_kept_literal(tmp_path):
    text = FRONT + (
        "\n***conformance tests***\n\n# runs\nIt prints {% raw %}{{ name }}{% endraw %}.\n\n"
        "***acceptance tests***\n")
    res, found = _run(tmp_path, text)
    assert found == [], found
    assert _ids(res.conformance_tests) == ["runs"], res.conformance_tests
    assert res.conformance_tests[0]["text"] == "It prints {{ name }}.", res.conformance_tests


# conformance scenario undefined-variable-names-file of test-file:test-file-liquid
def test_undefined_variable_names_file(tmp_path):
    text = FRONT + "\n***conformance tests***\n\n# runs\nIt prints {{ name }}.\n\n***acceptance tests***\n"
    res, found = _run(tmp_path, text)
    exp = [("undefined-liquid-variable", {"template": P, "engine_message": ""}, {"file": P})]
    got = [(n, {k: v for k, v in f.items() if k != "engine_message"} | {"engine_message": ""}, a)
           for n, f, a in found]
    assert got == exp, f"expected {exp}, got {found}"
    assert res.conformance_tests is None
    assert res.acceptance_tests is None


# conformance scenario include-not-found of test-file:test-file-liquid
def test_include_not_found(tmp_path):
    text = FRONT + '\n***conformance tests***\n\n# runs\n{% include "steps.txt" %}\n\n***acceptance tests***\n'
    _, found = _run(tmp_path, text)
    assert len(found) == 1, found
    n, f, a = found[0]
    assert n == "included-template-not-found" and a == {"file": P}, found
    assert f.get("template") == "steps.txt" and "engine_message" in f, found


# conformance scenario header-fault-and-liquid-fault of test-file:test-file-liquid
def test_header_fault_and_liquid_fault(tmp_path):
    text = ("---\nmodule: main\nfunc_id: entry-point\nowner: ana\n---\n\n***conformance tests***\n\n"
            "# runs\nIt runs {{ nothing }}.\n\n***acceptance tests***\n")
    _, found = _run(tmp_path, text)
    names = sorted(n for n, _, _ in found)
    assert names == ["test-file-unknown-frontmatter-key", "undefined-liquid-variable"], found
    for n, f, a in found:
        assert a == {"file": P}, found
        if n == "test-file-unknown-frontmatter-key":
            assert f == {"key": "owner"}, found
        else:
            assert f["template"] == P, found


# acceptance scenario liquid-before-lines of test-file:test-file-liquid
def test_liquid_before_lines(tmp_path):
    text = FRONT + ("\nStray {{ nothing }}.\n\n***conformance tests***\n\n# runs\nIt runs.\n\n"
                    "***acceptance tests***\n")
    _, found = _run(tmp_path, text)
    assert [n for n, _, _ in found] == ["undefined-liquid-variable"], found
    assert found[0][1]["template"] == P and found[0][2] == {"file": P}, found
