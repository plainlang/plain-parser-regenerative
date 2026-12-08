# conformance tests of chain:requires-chain
from plain_parser import read_project

IMPL = "***implementation reqs***\n\n- :Implementation: follows the %s rule.\n\n***functional specs***\n\n# %s-step\n:Implementation: does the %s step.\n"
MAIN_BODY = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def fm(*reqs):
    return "---\nrequires:\n" + "".join("  - %s\n" % r for r in reqs) + "---\n"


def mod(name, *reqs):
    return (fm(*reqs) if reqs else "") + IMPL % (name, name, name)


def _run(tmp_path, files):
    for n, t in files.items():
        (tmp_path / n).write_text(t)
    return read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)


def _names(res):
    return [m["name"] for m in res.modules]


def _f(res):
    return sorted(
        (f.name, {k: v for k, v in f.fields.items() if k != "yaml_error"}, f.about)
        for f in res.findings
    )


# conformance scenario requires-parent-only of chain:requires-chain
def test_requires_parent_only(tmp_path):
    res = _run(tmp_path, {"main.plain": fm("middle") + MAIN_BODY,
                          "middle.plain": mod("middle", "root"), "root.plain": mod("root")})
    assert res.findings == [], res.findings
    assert _names(res) == ["root", "middle", "main"], _names(res)


# conformance scenario requires-ancestors-any-order of chain:requires-chain
def test_requires_ancestors_any_order(tmp_path):
    res = _run(tmp_path, {"main.plain": fm("middle", "root") + MAIN_BODY,
                          "middle.plain": mod("middle", "root"), "root.plain": mod("root")})
    assert res.findings == [], res.findings
    assert _names(res) == ["root", "middle", "main"], _names(res)


# conformance scenario requires-every-ancestor of chain:requires-chain
def test_requires_every_ancestor(tmp_path):
    res = _run(tmp_path, {"main.plain": fm("first", "second", "third") + MAIN_BODY,
                          "first.plain": mod("first"),
                          "second.plain": mod("second", "first"),
                          "third.plain": mod("third", "first", "second")})
    assert res.findings == [], res.findings
    assert _names(res) == ["first", "second", "third", "main"], _names(res)


# conformance scenario entries-not-on-one-path of chain:requires-chain
def test_entries_not_on_one_path(tmp_path):
    res = _run(tmp_path, {"main.plain": fm("left", "right", "root") + MAIN_BODY,
                          "left.plain": mod("left", "root"), "right.plain": mod("right"),
                          "root.plain": mod("root")})
    assert _f(res) == [("required-modules-not-in-one-line", {"module": "right"}, {"file": "main.plain"})], res.findings


# conformance scenario no-implementation-reqs-with-requires of chain:requires-chain
def test_no_implementation_reqs_with_requires(tmp_path):
    main = fm("base") + "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
    res = _run(tmp_path, {"main.plain": main, "base.plain": mod("base")})
    assert _f(res) == [("missing-implementation-reqs", {}, {"file": "main.plain"})], res.findings


# conformance scenario required-module-missing of chain:requires-chain
def test_required_module_missing(tmp_path):
    main = "---\nrequires:\n  - [left]\n  - left\n  - gone\n---\n" + MAIN_BODY
    odd = "---\nrequires: [right\n---\n" + IMPL % ("odd", "odd", "odd")
    res = _run(tmp_path, {"main.plain": main, "left.plain": mod("left", "odd", "right"),
                          "odd.plain": odd, "right.plain": mod("right")})
    assert _f(res) == sorted([
        ("import-or-requires-item-not-module-name", {"directive": "requires"}, {"file": "main.plain"}),
        ("module-not-found", {"module": "gone"}, {"file": "main.plain"}),
        ("frontmatter-not-yaml", {}, {"file": "odd.plain"}),
    ]), res.findings
