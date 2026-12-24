import pytest

from plain_parser import concept_utils
from plain_parser.exceptions import PlainSyntaxError


def items(*lines):
    return [{"markdown": line} for line in lines]


def test_default_concepts():
    assert ":Implementation:" in concept_utils.DEFAULT_CONCEPTS
    assert len(concept_utils.DEFAULT_CONCEPTS) == 10


def test_defined_concepts():
    assert concept_utils.defined_concepts("- :Task:, :Todo: are things.") == [":Task:", ":Todo:"]
    assert concept_utils.defined_concepts("- A task is a thing.") == []
    assert concept_utils.defined_concepts("- :My Task: is a thing.") == []


def test_sort_puts_used_definitions_first():
    definitions = items("- :C: uses :B:.", "- :B: is b.\n  - It uses :A:.", "- :A: is a.", "- :Z: is z.")
    ordered = [d["markdown"][2:5] for d in concept_utils.sort_definitions(definitions)]
    assert ordered.index(":A:") < ordered.index(":B:") < ordered.index(":C:")
    assert len(ordered) == 4


def test_sort_accepts_a_definition_that_uses_its_own_concept():
    definitions = items("- :A: is an :A: thing.")
    assert concept_utils.sort_definitions(definitions) == definitions


def test_sort_rejects_a_cycle():
    with pytest.raises(PlainSyntaxError) as error:
        concept_utils.sort_definitions(items("- :A: uses :B:.", "- :B: uses :C:.", "- :C: uses :A:.", "- :D: is d."))
    assert all(token in str(error.value) for token in (":A:", ":B:", ":C:"))
    assert ":D:" not in str(error.value)


def test_validate_names_every_undefined_concept():
    tree = {"implementation reqs": items("- Use :Python:."), "functional specs": items("A :Task: and :Python:.")}
    with pytest.raises(PlainSyntaxError) as error:
        concept_utils.validate_concepts(tree, "module 'app'")
    assert ":Python:" in str(error.value) and ":Task:" in str(error.value)


def test_validate_rejects_a_predefined_concept_definition():
    tree = {"definitions": items("- :UnitTests: are tests.")}
    with pytest.raises(PlainSyntaxError):
        concept_utils.validate_concepts(tree, "module 'app'")
