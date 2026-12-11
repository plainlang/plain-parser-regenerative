"""Unit tests of the questions of a tree: func-ids, specifications, linked files and undefined concepts."""

import copy

import pytest

from plain_parser import plain_spec
from plain_parser.concepts import undefined_concepts
from plain_parser.exceptions import InvalidFridArgument, PlainSyntaxError


@pytest.fixture
def tree(read):
    result = read("tree-questions/multi")
    assert result.findings == []
    return result.tree


def test_the_constants_name_the_sections_and_the_scenario_lists():
    assert (
        plain_spec.DEFINITIONS,
        plain_spec.NON_FUNCTIONAL_REQUIREMENTS,
        plain_spec.TEST_REQUIREMENTS,
        plain_spec.FUNCTIONAL_REQUIREMENTS,
        plain_spec.CONFORMANCE_TESTS,
        plain_spec.ACCEPTANCE_TESTS,
    ) == ("definitions", "implementation reqs", "test reqs", "functional specs", "conformance_tests", "acceptance_tests")


@pytest.mark.parametrize(
    "text, expected",
    [("a", True), ("a1-b2", True), ("", False), ("a-", False), ("-a", False), ("A", False), ("a_b", False), ("a b", False)],
)
def test_what_is_a_func_id(text, expected):
    assert plain_spec.is_semantic_id(text) is expected


def test_the_walk_over_a_module_read_from_text(tree):
    assert list(plain_spec.get_frids(tree)) == ["first-step", "second-step", "third-step"]
    assert plain_spec.get_first_frid(tree) == "first-step"
    assert plain_spec.get_next_frid(tree, "first-step") == "second-step"
    assert plain_spec.get_previous_frid(tree, "third-step") == "second-step"
    assert plain_spec.get_frids_before(tree, "third-step") == ["first-step", "second-step"]
    assert plain_spec.get_frids_range(tree, "second-step") == ["second-step", "third-step"]


def test_a_tree_without_the_section_has_empty_lists_in_the_specifications():
    specifications, variables = plain_spec.get_specifications_for_frid(
        {"functional specs": [{"id": "only", "markdown": "Only."}]}, "only"
    )
    assert specifications == {
        "definitions": [],
        "implementation reqs": [],
        "test reqs": [],
        "functional specs": ["Only."],
        "conformance_tests": [],
        "acceptance_tests": [],
    }
    assert variables is None


def test_specifications_of_a_module_replace_each_code_variable_by_its_value(tree):
    before = copy.deepcopy(tree)
    specifications, variables = plain_spec.get_specifications_for_frid(tree, "second-step")
    assert variables == {"file": "app.py"}
    assert specifications["implementation reqs"] == [
        "- :Implementation: reads app.py, see `[resource]the guide`."
    ]
    assert specifications["functional specs"][1] == ":Implementation: uses app.py and :Crate:."
    kept, _ = plain_spec.get_specifications_for_frid(tree, "second-step", replace_code_variables=False)
    assert kept["functional specs"][1] == ":Implementation: uses {{ file }} and :Crate:."
    assert tree == before


def test_the_specifications_of_the_first_func_id_hold_no_later_body(tree):
    specifications, variables = plain_spec.get_specifications_for_frid(tree, "first-step")
    assert specifications["functional specs"] == [":Implementation: runs :Task: with `[resource]the notes`."]
    assert variables == {"file": "app.py"}


def test_links_of_a_module_come_sorted_with_their_sections(tree):
    assert plain_spec.collect_linked_resources(tree) == [
        {"text": "the guide", "target": "docs/guide.md", "sections": ["definitions", "implementation reqs"]},
        {"text": "the notes", "target": "notes.md", "sections": ["functional specs"]},
    ]
    assert plain_spec.collect_linked_resources(tree, sections=["functional specs"], func_id="first-step") == [
        {"text": "the notes", "target": "notes.md", "sections": ["functional specs"]}
    ]
    assert plain_spec.collect_linked_resources(tree, sections=["no such section"]) == []


def test_a_named_section_the_tree_lacks_gives_no_link():
    assert plain_spec.collect_linked_resources({"functional specs": []}, sections=["test reqs"]) == []


def test_the_concepts_a_text_uses_that_a_module_does_not_define(tree):
    assert undefined_concepts(":Task: and :Job: and :Crate: and :Crate: and :UnitTests:.", tree) == [":Crate:"]
    assert undefined_concepts("a:b: `:Task:` x:Y: :Z:", tree) == [":Z:"]
    assert undefined_concepts("", tree) == []


def test_a_definitions_entry_without_a_definition_defines_nothing():
    tree = {"definitions": [{"markdown": "- A shelf is a rack, :Shelf: here."}]}
    assert undefined_concepts(":Shelf:", tree) == [":Shelf:"]


def test_the_string_form_of_an_error_is_its_message():
    tree = {"functional specs": [{"id": "alpha", "markdown": "A."}]}
    with pytest.raises(InvalidFridArgument) as caught:
        plain_spec.get_next_frid(tree, "beta")
    assert (caught.value.name, caught.value.fields) == ("func-id-not-found", {"func_id": "beta"})
    assert str(caught.value) == "Functionality beta does not exist."
    with pytest.raises(InvalidFridArgument) as caught:
        plain_spec.get_frids_range(tree, "alpha", "omega")
    assert str(caught.value) == "Invalid end functionality ID: omega. Valid IDs are: ['alpha']."
    with pytest.raises(PlainSyntaxError) as caught:
        plain_spec.collect_linked_resources(
            {
                "definitions": [
                    {"markdown": "a", "linked_resources": [{"text": "t", "target": "a.md"}, {"text": "t", "target": "b.md"}]}
                ]
            }
        )
    assert str(caught.value) == "The file b.md is linked to multiple linked resources with the same text: t"
