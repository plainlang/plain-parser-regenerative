# conformance tests of chain:renderable-module
from plain_parser import read_project

FS = """***functional specs***

# entry-point
:Implementation: has an entry point.
"""
SHARED = """***implementation reqs***

- :Implementation: follows the shared rule.
"""


def _run(tmp_path, files):
    for n, t in files.items():
        (tmp_path / n).write_text(t)
    return read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)


def _f(res):
    return sorted((f.name, f.fields, f.about) for f in res.findings)


# conformance scenario implementation-reqs-from-import of chain:renderable-module
def test_implementation_reqs_from_import(tmp_path):
    res = _run(tmp_path, {"main.plain": "---\nimport:\n  - shared\n---\n" + FS, "shared.plain": SHARED})
    assert res.findings == [], res.findings
    assert len(res.modules) == 1 and res.modules[0]["name"] == "main"
    got = res.modules[0]["tree"]["implementation reqs"]
    assert [i["markdown"] for i in got] == ["- :Implementation: follows the shared rule."], got


# conformance scenario no-implementation-reqs of chain:renderable-module
def test_no_implementation_reqs(tmp_path):
    res = _run(tmp_path, {"main.plain": FS})
    assert _f(res) == [("missing-implementation-reqs", {}, {"file": "main.plain"})], res.findings


# conformance scenario no-functional-specs-before-no-implementation-reqs of chain:renderable-module
def test_no_functional_specs_before_no_implementation_reqs(tmp_path):
    res = _run(tmp_path, {"main.plain": "***definitions***\n\n- :Task: is a unit of work.\n"})
    assert _f(res) == [("missing-functional-specs", {}, {"file": "main.plain"})], res.findings


# acceptance scenario frontmatter-list-not-followed of chain:renderable-module
def test_frontmatter_list_not_followed(tmp_path):
    res = _run(tmp_path, {"main.plain": "---\nimport: [shared\n---\n" + FS, "shared.plain": SHARED})
    got = [(f.name, {k: v for k, v in f.fields.items() if k != "yaml_error"}, f.about) for f in res.findings]
    assert got == [("frontmatter-not-yaml", {}, {"file": "main.plain"})], res.findings
