# conformance tests of module-structure:section-tree
from plain_parser import read_module


def _run(tmp_path, main):
    return read_module(str(tmp_path / "main.plain"), main, [str(tmp_path)])


# conformance scenario implementation-reqs-marker-alone of module-structure:section-tree
def test_implementation_reqs_marker_alone(tmp_path):
    res = _run(tmp_path, "***implementation reqs***\n")
    assert res.findings == [], res.findings
    assert res.tree == {"implementation reqs": []}, res.tree


# conformance scenario structure-fault-leaves-no-tree of module-structure:section-tree
def test_structure_fault_leaves_no_tree(tmp_path):
    main = (
        "***implementation reqs***\n\n"
        "- :Implementation: is built from this module alone.\n- > A note.\n\n"
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
    )
    res = _run(tmp_path, main)
    got = [(f.name, f.fields, f.about) for f in res.findings]
    assert got == [("list-item-empty-or-starts-with-comment", {},
                    {"file": "main.plain", "section": "implementation reqs", "item": 2})], got
    assert res.tree is None, res.tree
