# conformance tests of tree-questions:resource-collection
import pytest
from plain_parser import plain_spec as ps
from plain_parser.exceptions import InvalidFridArgument, PlainSyntaxError


def L(text, target):
    return {"text": text, "target": target}


def S(id, text, links):
    return {"id": id, "text": text, "linked_resources": links}


def E(text, target, sections):
    return {"text": text, "target": target, "sections": sections}


def _full(extra=None):
    t = {
        "definitions": [{"markdown": "- :Task: is a unit, see `[resource]the notes`.",
                         "linked_resources": [L("the notes", "notes.md")]}],
        "implementation reqs": [{"markdown": "- Read `[resource]the zeta`.",
                                 "linked_resources": [L("the zeta", "zeta.md")]}],
        "test reqs": [],
        "functional specs": [
            {"id": "alpha", "markdown": "x", "linked_resources": [L("the notes", "notes.md")],
             "conformance_tests": [S("alpha-runs", "x", [L("an aside", "aside.md")]),
                                   S("alpha-notes", "x", [L("the notes", "notes.md")])],
             "acceptance_tests": []},
            {"id": "beta", "markdown": "x", "linked_resources": [L("the beta notes", "beta.md")],
             "conformance_tests": [S("beta-runs", "x", [L("the gamma", "gamma.md")])],
             "acceptance_tests": []},
            {"id": "gamma", "markdown": "x", "linked_resources": [],
             "conformance_tests": [], "acceptance_tests": []},
        ],
    }
    return t


def _chk(got, exp):
    assert got == exp, f"expected {exp!r}, got {got!r}"




# conformance scenario one-entry-per-file of tree-questions:resource-collection
def test_one_entry_per_file():
    got = ps.collect_linked_resources(_full(), include_scenarios=True)
    _chk(got, [E("an aside", "aside.md", ["functional specs"]),
               E("the beta notes", "beta.md", ["functional specs"]),
               E("the gamma", "gamma.md", ["functional specs"]),
               E("the notes", "notes.md", ["definitions", "functional specs", "functional specs"]),
               E("the zeta", "zeta.md", ["implementation reqs"])])


# conformance scenario stops-at-func-id of tree-questions:resource-collection
def test_stops_at_func_id():
    got = ps.collect_linked_resources(_full(), include_scenarios=True, func_id="alpha")
    _chk(got, [E("an aside", "aside.md", ["functional specs"]),
               E("the notes", "notes.md", ["definitions", "functional specs", "functional specs"]),
               E("the zeta", "zeta.md", ["implementation reqs"])])


# conformance scenario scenarios-only-when-asked of tree-questions:resource-collection
def test_scenarios_only_when_asked():
    t = _full()
    _chk(ps.collect_linked_resources(t),
         [E("the beta notes", "beta.md", ["functional specs"]),
          E("the notes", "notes.md", ["definitions", "functional specs"]),
          E("the zeta", "zeta.md", ["implementation reqs"])])
    _chk(ps.collect_linked_resources(t, sections=["implementation reqs"]),
         [E("the zeta", "zeta.md", ["implementation reqs"])])


# conformance scenario scenarios-of-the-func-id-alone of tree-questions:resource-collection
def test_scenarios_of_the_func_id_alone():
    got = ps.collect_linked_resources(_full(), include_scenarios=True, func_id="beta")
    _chk(got, [E("the beta notes", "beta.md", ["functional specs"]),
               E("the gamma", "gamma.md", ["functional specs"]),
               E("the notes", "notes.md", ["definitions", "functional specs"]),
               E("the zeta", "zeta.md", ["implementation reqs"])])


# conformance scenario texts-in-code-point-order of tree-questions:resource-collection
def test_texts_in_code_point_order():
    names = ["b", "é", "B", "😀", "a", "Ａ"]
    t = {"implementation reqs": [
        {"markdown": f"- See `[resource]{n}`.", "linked_resources": [L(n, f"{i}.md")]}
        for i, n in enumerate(names)]}
    got = ps.collect_linked_resources(t)
    _chk(got, [E("B", "2.md", ["implementation reqs"]), E("a", "4.md", ["implementation reqs"]),
               E("b", "0.md", ["implementation reqs"]), E("é", "1.md", ["implementation reqs"]),
               E("Ａ", "5.md", ["implementation reqs"]), E("😀", "3.md", ["implementation reqs"])])


def _two(text2, target2):
    return {
        "definitions": [{"markdown": "- :Task: is a unit, see `[resource]the notes`.",
                         "linked_resources": [L("the notes", "notes.md")]}],
        "functional specs": [{"id": "alpha", "markdown": "x", "linked_resources": [L(text2, target2)],
                              "conformance_tests": [], "acceptance_tests": []}]}


# conformance scenario target-under-second-text of tree-questions:resource-collection
def test_target_under_second_text():
    with pytest.raises(PlainSyntaxError) as e:
        ps.collect_linked_resources(_two("other notes", "notes.md"))
    assert e.value.name == "same-file-under-two-link-texts"
    assert e.value.fields == {"text": "other notes", "target": "notes.md"}, e.value.fields


# conformance scenario text-for-second-target of tree-questions:resource-collection
def test_text_for_second_target():
    with pytest.raises(PlainSyntaxError) as e:
        ps.collect_linked_resources(_two("the notes", "alpha.md"))
    assert e.value.name == "same-link-text-for-two-files"
    assert e.value.fields == {"text": "the notes", "target": "alpha.md"}, e.value.fields


# conformance scenario unknown-func-id of tree-questions:resource-collection
def test_unknown_func_id():
    t = {"functional specs": [{"id": "alpha", "markdown": "x", "linked_resources": [],
                               "conformance_tests": [], "acceptance_tests": []}]}
    with pytest.raises(InvalidFridArgument) as e:
        ps.collect_linked_resources(t, func_id="delta")
    assert e.value.name == "func-id-not-found"
    assert e.value.fields == {"func_id": "delta"}, e.value.fields
