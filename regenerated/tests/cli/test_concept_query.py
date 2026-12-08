# conformance tests of tree-questions:concept-query
from plain_parser.concepts import undefined_concepts

_IMPL = {"markdown": "- :Implementation: is built from this module alone."}
_FS = {"id": "entry-point", "markdown": ":Implementation: has an entry point.",
       "linked_resources": [], "conformance_tests": [], "acceptance_tests": []}


def _check(tree, text, expected):
    got = undefined_concepts(text, tree)
    assert got == expected, f"text {text!r}: expected {expected!r}, got {got!r}"


# conformance scenario undefined-in-first-use-order of tree-questions:concept-query
def test_undefined_in_first_use_order():
    tree = {"definitions": [], "implementation reqs": [_IMPL], "test reqs": [], "functional specs": [_FS]}
    _check(tree, "A :Shelf: holds a :Task: on a :Shelf: for :Implementation:.", [":Shelf:", ":Task:"])


# conformance scenario defined-concept-left-out of tree-questions:concept-query
def test_defined_concept_left_out():
    tree = {"definitions": [
        {"markdown": "- :Shelf: is a rack."},
        {"markdown": "- {{ c }} is a crate.", "code_variables": [{"name": "c", "value": ":Crate:"}]}],
        "implementation reqs": [_IMPL], "test reqs": [], "functional specs": [_FS]}
    _check(tree, "A :Shelf: holds a :Task: in a :Crate:.", [":Task:"])


# conformance scenario colon-after-digit-opens-no-token of tree-questions:concept-query
def test_colon_after_digit_opens_no_token():
    tree = {"definitions": [], "implementation reqs": [], "test reqs": [], "functional specs": [_FS]}
    _check(tree, "It meets at 10:30:00.", [])
