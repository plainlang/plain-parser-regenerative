"""Support for the conformance tests of the tree-questions module: asking questions of a tree and comparing answers."""

import copy

import pytest

from plain_parser.concepts import undefined_concepts
from plain_parser.exceptions import InvalidFridArgument, PlainSyntaxError
from plain_parser.plain_spec import (
    collect_linked_resources,
    get_first_frid,
    get_frids,
    get_frids_before,
    get_frids_range,
    get_next_frid,
    get_previous_frid,
    get_specifications_for_frid,
    is_semantic_id,
)


def complete(tree):
    """A part the schema always gives and a scenario's `tree in` block leaves out is given empty."""
    tree = copy.deepcopy(tree)
    for entry in tree.get("functional specs", []):
        entry.setdefault("linked_resources", [])
        entry.setdefault("conformance_tests", [])
        entry.setdefault("acceptance_tests", [])
        for name in ("conformance_tests", "acceptance_tests"):
            for scenario in entry[name]:
                scenario.setdefault("linked_resources", [])
    return tree


def answer_of(tree, question):
    """The answer to one question of the `asked` block, or its error as `error` holds it."""
    kind = question["question"]
    try:
        if kind == "func-ids":
            return list(get_frids(tree))
        if kind == "first":
            return get_first_frid(tree)
        if kind == "next":
            return get_next_frid(tree, question["func_id"])
        if kind == "previous":
            return get_previous_frid(tree, question["func_id"])
        if kind == "ahead":
            return get_frids_before(tree, question["func_id"])
        if kind == "range":
            return get_frids_range(tree, question["start"], question.get("end"))
        if kind == "is func-id":
            return is_semantic_id(question["text"])
        if kind == "specifications":
            specs, variables = get_specifications_for_frid(
                tree, question["func_id"], not question.get("keep code variables", False)
            )
            return {**specs, "code variables": variables}
        if kind == "links":
            return collect_linked_resources(
                tree,
                question.get("sections"),
                question.get("scenarios", False),
                question.get("func_id"),
            )
        if kind == "undefined concepts":
            return undefined_concepts(question["text"], tree)
    except (InvalidFridArgument, PlainSyntaxError) as error:
        return {"error": {"name": error.name, "fields": error.fields}}
    raise AssertionError(f"unknown question {kind}")


class Questions:
    def ask(self, tree, asked, answer):
        """Ask each question of the `asked` block of the tree and compare each answer exactly with the `answer` block."""
        tree = complete(tree)
        assert [answer_of(tree, question) for question in asked] == answer


@pytest.fixture
def questions():
    return Questions()
