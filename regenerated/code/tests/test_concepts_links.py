import pytest

from plain_parser.concepts import undefined_concepts
from plain_parser.exceptions import InvalidFridArgument, PlainSyntaxError
from plain_parser.plain_spec import collect_linked_resources


def L(t, g):
    return {"text": t, "target": g}


TREE = {
    "definitions": [
        {"markdown": "- :A:, :B: x", "linked_resources": [L("b", "b.md")]},
        {"markdown": "- {{ n }}", "code_variables": [{"name": "n", "value": ":C:"}]},
    ],
    "implementation reqs": [{"markdown": "- x", "linked_resources": [L("B", "B.md"), L("b", "b.md")]}],
    "functional specs": [
        {"id": "one", "markdown": "x", "linked_resources": [L("a", "a.md")],
         "conformance_tests": [{"id": "s", "text": "t", "linked_resources": [L("é", "e.md")]}],
         "acceptance_tests": []},
        {"id": "two", "markdown": "x", "linked_resources": [L("z", "z.md")],
         "conformance_tests": [], "acceptance_tests": []},
    ],
}  # fmt: skip


def test_concepts():
    text = ":A: :X: x:Y: :C: :Implementation: :X: :Z:"
    assert undefined_concepts(text, TREE) == [":X:", ":Z:"]


def test_collect():
    r = collect_linked_resources(TREE)
    assert [e["text"] for e in r] == ["B", "a", "b", "z"]
    assert r[2]["sections"] == ["definitions", "implementation reqs"]
    r = collect_linked_resources(TREE, ["functional specs"], True, "one")
    assert [e["text"] for e in r] == ["a", "é"]
    assert r[1]["sections"] == ["functional specs"]
    with pytest.raises(InvalidFridArgument):
        collect_linked_resources(TREE, func_id="nope")


def test_conflicts():
    t = {"definitions": [{"markdown": "- :A:", "linked_resources": [L("a", "1"), L("a", "2")]}]}
    with pytest.raises(PlainSyntaxError) as e:
        collect_linked_resources(t)
    assert e.value.name == "same-link-text-for-two-files"
    assert e.value.fields == {"text": "a", "target": "2"}
    t = {"definitions": [{"markdown": "- :A:", "linked_resources": [L("a", "1"), L("b", "1")]}]}
    with pytest.raises(PlainSyntaxError) as e:
        collect_linked_resources(t)
    assert e.value.name == "same-file-under-two-link-texts"
