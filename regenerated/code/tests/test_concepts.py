"""Unit tests of the concept checks of a project: undefined concepts, duplicates, cycles and the definition order."""

from conftest import shown

FILE = {"file": "main.plain"}


def findings_named(result, name):
    return [f for f in result.findings if f.name == name]


def test_an_undefined_concept_has_the_line_of_its_item_and_of_its_functionality(project):
    result = project("main.plain", "concepts/undefined-line")
    found = findings_named(result, "undefined-concept")
    assert [(f.fields["concept"], f.line) for f in found] == [(":Gap:", 12), (":Hole:", 16)]
    assert found[0].about == {**FILE, "section": "implementation reqs", "item": 2}
    assert found[1].about == {**FILE, "section": "functional specs", "func_id": "entry-point"}


def test_a_concept_in_a_code_span_is_a_concept_token(project):
    result = project("main.plain", "concepts/code-span-concept")
    assert [f.fields["concept"] for f in result.findings] == [":Ghost:"]


def test_a_code_variable_may_write_the_defined_concept(project):
    result = project("main.plain", "concepts/code-variable-definition")
    assert result.findings == []


def test_a_concept_listed_twice_in_one_definition_is_defined_twice(project):
    result = project("main.plain", "concepts/same-item-twice")
    assert [shown(f) for f in result.findings] == [("concept-defined-twice", {"concepts": [":A:"]}, FILE)]


def test_separate_cycles_are_found_from_their_earliest_concepts(project):
    result = project("main.plain", "concepts/two-components")
    (found,) = result.findings
    assert (found.name, found.fields["count"], found.fields["cycles"]) == (
        "circular-definitions",
        2,
        [":A: -> :B: -> :A:", ":C: -> :D: -> :C:"],
    )
    assert found.about == FILE and found.line is None
    assert "Cycle 1: :A: -> :B: -> :A:\n- :A: uses :B:.\n- :B: uses :A:." in found.message
    assert found.message.startswith("Plain syntax error: Found 2 cycle(s) in concept definitions.")


def test_a_long_cycle_is_written_in_full(project):
    result = project("main.plain", "concepts/long-cycle")
    assert result.findings[0].fields["cycles"] == [":A: -> :B: -> :C: -> :D: -> :E: -> :F: -> :A:"]


def test_the_definitions_of_a_module_with_cycles_are_still_in_the_tree(project):
    result = project("main.plain", "concepts/two-components")
    assert len(result.modules[0]["tree"]["definitions"]) == 5
    assert result.modules[0]["tree"]["definitions"][0]["markdown"] == "- :E: is a leaf."


def test_a_used_concept_nothing_defines_does_not_stop_the_sort(project):
    result = project("main.plain", "concepts/sort-with-undefined")
    assert [item["markdown"] for item in result.modules[0]["tree"]["definitions"]] == [
        "- :A: is a letter.",
        "- :B: uses :A: and :Z:.",
    ]
    assert [f.name for f in result.findings] == ["undefined-concept"]


def test_a_module_with_an_unmerged_import_gives_no_concept_finding(project):
    result = project("main.plain", "concepts/unmerged-skips-concepts")
    assert [f.name for f in result.findings] == ["module-not-found"]
