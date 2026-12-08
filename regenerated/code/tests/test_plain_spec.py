import pytest

from plain_parser.exceptions import InvalidFridArgument, PlainSyntaxError
from plain_parser import plain_spec as ps


def fs(i, md="m", conf=(), acc=(), cv=None):
    d = {"id": i, "markdown": md, "linked_resources": [],
         "conformance_tests": list(conf), "acceptance_tests": list(acc)}
    if cv:
        d["code_variables"] = cv
    return d


TREE = {
    "definitions": [{"markdown": "- d {{ a }}", "code_variables": [{"name": "a", "value": "1"}]}],
    "functional specs": [fs("one"), fs("two", "t {{ a }}", [{"id": "c", "text": "x {{ a }}", "linked_resources": [],
                           "code_variables": [{"name": "a", "value": "1"}]}], [{"id": "z", "text": "q", "linked_resources": []}],
                          [{"name": "a", "value": "1"}]), fs("three")],
}


def err(call, *a):
    with pytest.raises(Exception) as e:
        call(TREE, *a)
    return e.value


def test_walk():
    assert list(ps.get_frids(TREE)) == ["one", "two", "three"]
    assert ps.get_first_frid(TREE) == "one" and ps.get_first_frid({}) is None
    assert ps.get_next_frid(TREE, "one") == "two" and ps.get_next_frid(TREE, "three") is None
    assert ps.get_previous_frid(TREE, "one") is None and ps.get_previous_frid(TREE, "three") == "two"
    assert ps.get_frids_before(TREE, "three") == ["one", "two"]
    assert ps.get_frids_range(TREE, "two") == ["two", "three"]
    assert ps.get_frids_range(TREE, "two", "two") == ["two"]
    assert ps.is_semantic_id("a-1") and not ps.is_semantic_id("A") and not ps.is_semantic_id("a--b")


def test_walk_errors():
    for f in (ps.get_next_frid, ps.get_previous_frid, ps.get_frids_before):
        e = err(f, "x")
        assert isinstance(e, InvalidFridArgument) and e.name == "func-id-not-found" and e.fields == {"func_id": "x"}
        assert str(e) == "Functionality x does not exist."
    e = err(ps.get_frids_range, "x", "y")
    assert e.name == "range-start-not-found" and e.fields["func_ids"] == ["one", "two", "three"]
    assert "['one', 'two', 'three']" in str(e)
    assert err(ps.get_frids_range, "one", "y").name == "range-end-not-found"
    e = err(ps.get_frids_range, "three", "one")
    assert e.name == "range-start-after-end" and e.fields == {"start": "three", "end": "one"}


def test_assembly():
    r, cv = ps.get_specifications_for_frid(TREE, "two")
    assert r["definitions"] == ["- d 1"] and r["implementation reqs"] == [] and r["test reqs"] == []
    assert r["functional specs"] == ["m", "t 1"]
    assert r["conformance_tests"] == [{"id": "c", "text": "x 1"}]
    assert r["acceptance_tests"] == [{"id": "z", "text": "q"}]
    assert cv == {"a": "1"}
    r, _ = ps.get_specifications_for_frid(TREE, "two", False)
    assert r["definitions"] == ["- d {{ a }}"]
    assert TREE["definitions"][0]["markdown"] == "- d {{ a }}"
    r, cv = ps.get_specifications_for_frid({"functional specs": [fs("one")]}, "one")
    assert cv is None


def test_assembly_errors():
    assert err(ps.get_specifications_for_frid, "x").name == "func-id-not-found"
    t = {"definitions": [{"markdown": "a", "code_variables": [{"name": "n", "value": "1"}]}],
         "functional specs": [fs("one", cv=[{"name": "n", "value": "2"}])]}
    with pytest.raises(PlainSyntaxError) as e:
        ps.get_specifications_for_frid(t, "one")
    assert e.value.fields == {"name": "n", "first_value": "1", "second_value": "2"}
