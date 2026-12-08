# conformance tests of tree-questions:functionality-walk
import pytest
from plain_parser import plain_spec as ps
from plain_parser.exceptions import InvalidFridArgument


def _tree(*ids):
    return {"functional specs": [
        {"id": i, "markdown": f":Implementation: does {i}.", "linked_resources": [],
         "conformance_tests": [], "acceptance_tests": []} for i in ids]}


def _ask(tree, q):
    k = q["question"]
    if k == "func-ids":
        return list(ps.get_frids(tree))
    if k == "first":
        return ps.get_first_frid(tree)
    if k == "is func-id":
        return ps.is_semantic_id(q["text"])
    if k == "next":
        return ps.get_next_frid(tree, q["func_id"])
    if k == "previous":
        return ps.get_previous_frid(tree, q["func_id"])
    if k == "ahead":
        return ps.get_frids_before(tree, q["func_id"])
    if k == "range":
        if "end" in q:
            return ps.get_frids_range(tree, q["start"], q["end"])
        return ps.get_frids_range(tree, q["start"])
    raise AssertionError(k)


def _check(tree, qs, answers):
    assert len(qs) == len(answers)
    for q, a in zip(qs, answers):
        got = _ask(tree, q)
        assert got == a, f"{q}: expected {a!r}, got {got!r}"


def _err(tree, q, name, fields):
    with pytest.raises(InvalidFridArgument) as e:
        _ask(tree, q)
    assert (e.value.name, e.value.fields) == (name, fields), (q, e.value.name, e.value.fields)


ABC = ("alpha", "beta", "gamma")


# conformance scenario func-ids-in-module-order of tree-questions:functionality-walk
def test_func_ids_in_module_order():
    _check(_tree("zeta", "alpha", "mid"),
           [{"question": "func-ids"}, {"question": "first"},
            {"question": "is func-id", "text": "entry-point"},
            {"question": "is func-id", "text": "a--b"}],
           [["zeta", "alpha", "mid"], "zeta", True, False])


# conformance scenario no-first-without-functionalities of tree-questions:functionality-walk
def test_no_first_without_functionalities():
    t = {"implementation reqs": [{"markdown": "- :Implementation: is built from this module alone."}]}
    _check(t, [{"question": "func-ids"}, {"question": "first"}], [[], None])


# conformance scenario next-and-previous of tree-questions:functionality-walk
def test_next_and_previous():
    _check(_tree(*ABC),
           [{"question": "next", "func_id": "alpha"}, {"question": "previous", "func_id": "beta"},
            {"question": "next", "func_id": "gamma"}, {"question": "previous", "func_id": "alpha"}],
           ["beta", "alpha", None, None])


# conformance scenario ahead-of-a-func-id of tree-questions:functionality-walk
def test_ahead_of_a_func_id():
    _check(_tree(*ABC),
           [{"question": "ahead", "func_id": "gamma"}, {"question": "ahead", "func_id": "alpha"}],
           [["alpha", "beta"], []])


# conformance scenario range-with-and-without-end of tree-questions:functionality-walk
def test_range_with_and_without_end():
    _check(_tree(*ABC),
           [{"question": "range", "start": "beta"},
            {"question": "range", "start": "beta", "end": "gamma"},
            {"question": "range", "start": "beta", "end": "beta"}],
           [["beta", "gamma"], ["beta", "gamma"], ["beta"]])


# conformance scenario unknown-func-id of tree-questions:functionality-walk
def test_unknown_func_id():
    t = _tree(*ABC)
    for k in ("next", "previous", "ahead"):
        _err(t, {"question": k, "func_id": "delta"}, "func-id-not-found", {"func_id": "delta"})


# conformance scenario range-unknown-start-and-end of tree-questions:functionality-walk
def test_range_unknown_start_and_end():
    _err(_tree(*ABC), {"question": "range", "start": "delta", "end": "omega"},
         "range-start-not-found", {"start": "delta", "func_ids": list(ABC)})


# conformance scenario range-unknown-end of tree-questions:functionality-walk
def test_range_unknown_end():
    _err(_tree(*ABC), {"question": "range", "start": "alpha", "end": "delta"},
         "range-end-not-found", {"end": "delta", "func_ids": list(ABC)})


# conformance scenario range-end-ahead-of-start of tree-questions:functionality-walk
def test_range_end_ahead_of_start():
    _err(_tree(*ABC), {"question": "range", "start": "gamma", "end": "alpha"},
         "range-start-after-end", {"start": "gamma", "end": "alpha"})
