import pytest

from plain_parser import plain_spec


def tree():
    return {
        "implementation reqs": [{"markdown": "- Use {{ lang }}.", "code_variables": [{"name": "lang", "value": "Python"}]}],
        "functional specs": [
            {"id": "one", "markdown": "One.", "linked_resources": [{"text": "a", "target": "a.md"}],
             "conformance_tests": [{"id": "s", "text": "In {{ lang }}.", "linked_resources": [{"text": "c", "target": "c.md"}]}],
             "acceptance_tests": []},
            {"id": "two", "markdown": "Two.", "linked_resources": [{"text": "a", "target": "a.md"}, {"text": "b", "target": "b.md"}],
             "conformance_tests": [], "acceptance_tests": []},
        ],
    }


def test_placeholders_in_reqs_and_scenarios_are_replaced():
    specifications, variables = plain_spec.get_specifications_for_frid(tree(), "one")
    assert specifications["implementation reqs"] == ["- Use Python."]
    assert specifications["conformance_tests"] == [{"id": "s", "text": "In Python."}]
    assert variables == {"lang": "Python"}
    kept, _ = plain_spec.get_specifications_for_frid(tree(), "one", replace_code_variables=False)
    assert kept["implementation reqs"] == ["- Use {{ lang }}."]


def test_resource_linked_two_times_in_a_section_is_listed_once():
    resources = []
    assert plain_spec.collect_linked_resources(tree(), resources, None, False) is False
    assert resources == [
        {"text": "a", "target": "a.md", "sections": ["functional specs"]},
        {"text": "b", "target": "b.md", "sections": ["functional specs"]},
    ]


def test_scenario_links_only_of_the_given_functionality():
    resources = []
    assert plain_spec.collect_linked_resources(tree(), resources, None, True, "two") is True
    assert [resource["text"] for resource in resources] == ["a", "b"]


def test_range_through_the_last_one():
    assert plain_spec.get_frids_range(tree(), "one") == ["one", "two"]
    with pytest.raises(plain_spec.InvalidFridArgument):
        plain_spec.get_frids_range(tree(), "two", "one")


def test_hash_value_is_the_hash_of_the_indented_json_text():
    assert plain_spec.get_hash_value(["a"]) == plain_spec.hash_text('[\n    "a"\n]')
