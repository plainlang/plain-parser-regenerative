# conformance tests of test-file:test-file-header
from plain_parser import read_test_file

P = "tests/main/entry-point.plain"
BODY = "\n***conformance tests***\n\n# runs\nIt runs.\n\n***acceptance tests***\n"


def _run(tmp_path, text):
    res = read_test_file(P, text, [str(tmp_path)])
    found = sorted(
        ((f.name, f.fields, f.about) for f in res.findings), key=repr
    )
    return res, found


def _check(tmp_path, front, expected):
    text = front + BODY if front is not None else BODY.lstrip("\n")
    res, found = _run(tmp_path, text)
    exp = sorted(((n, fl, {"file": P}) for n, fl in expected), key=repr)
    exp_found = found
    if any(n == "test-file-frontmatter-not-yaml" for n, _, _ in found):
        exp_found = [(n, {}, a) for n, _, a in found]
    assert exp_found == exp, f"expected {exp}, got {found}"


# conformance scenario invalid-frontmatter of test-file:test-file-header
def test_invalid_frontmatter(tmp_path):
    _check(tmp_path, "---\nmodule: [main\nfunc_id: entry-point\n---\n",
           [("test-file-frontmatter-not-yaml", {})])


# conformance scenario missing-func-id of test-file:test-file-header
def test_missing_func_id(tmp_path):
    _check(tmp_path, "---\nmodule: main\n---\n",
           [("test-file-without-module-and-func-id", {})])


# conformance scenario extra-key of test-file:test-file-header
def test_extra_key(tmp_path):
    _check(tmp_path,
           "---\nmodule: main\nfunc_id: entry-point\nowner: ana\ndescription: Smoke tests.\n---\n",
           [("test-file-unknown-frontmatter-key", {"key": "owner"}),
            ("test-file-unknown-frontmatter-key", {"key": "description"})])


# conformance scenario empty-func-id of test-file:test-file-header
def test_empty_func_id(tmp_path):
    _check(tmp_path, '---\nmodule: main\nfunc_id: ""\n---\n',
           [("test-file-empty-frontmatter-key", {"key": "func_id"})])


# conformance scenario no-frontmatter of test-file:test-file-header
def test_no_frontmatter(tmp_path):
    _check(tmp_path, None, [("test-file-without-module-and-func-id", {})])


# conformance scenario spaces-only-module of test-file:test-file-header
def test_spaces_only_module(tmp_path):
    _check(tmp_path, '---\nmodule: "  "\nfunc_id: entry-point\n---\n',
           [("test-file-empty-frontmatter-key", {"key": "module"})])


# conformance scenario list-value-is-empty-key of test-file:test-file-header
def test_list_value_is_empty_key(tmp_path):
    _check(tmp_path, "---\nmodule: [main]\nfunc_id: entry-point\n---\n",
           [("test-file-empty-frontmatter-key", {"key": "module"})])


# conformance scenario duplicate-key of test-file:test-file-header
def test_duplicate_key(tmp_path):
    _check(tmp_path, "---\nmodule: main\nmodule: main\nfunc_id: entry-point\n---\n",
           [("test-file-frontmatter-not-yaml", {})])


# conformance scenario padded-values of test-file:test-file-header
def test_padded_values(tmp_path):
    res, found = _run(tmp_path, '---\nmodule: " main"\nfunc_id: 5\n---\n' + BODY)
    assert found == [], f"expected no findings, got {found}"
    assert (res.module, res.func_id) == ("main", "5"), (res.module, res.func_id)
