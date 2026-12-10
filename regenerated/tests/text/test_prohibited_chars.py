"""Conformance tests of the functionality prohibited-chars."""


def test_checked_code_variable_recorded(scenario):
    scenario.write(
        "main.plain",
        scenario.WELL_FORMED + 'The entry file is {% include "entry.liquid", main_file: "my_app.py" %}.\n',
    )
    scenario.write("entry.liquid", '{{ main_file | prohibited_chars: "-" | code_variable }}\n')
    result = scenario.read()
    scenario.check_code_variables(result, [{"name": "main_file", "value": "my_app.py"}])
    scenario.check_findings(result, [])


def test_true_checked_as_printed(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED + '\n{% assign flag = true %}\nThe flag is {{ flag | prohibited_chars: "T" }}.\n'
    )
    scenario.check_text(result, scenario.WELL_FORMED + "\n\nThe flag is true.\n")
    scenario.check_findings(result, [])


def test_later_character_of_argument(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED
        + '\n{% assign name = "Main Class-Two" %}\nThe class is named {{ name | prohibited_chars: "x- " }}.\n'
    )
    scenario.check_findings(
        result,
        [
            {
                "name": "prohibited-character-in-value",
                "fields": {"character": "-", "value": "Main Class-Two"},
                "about": {"file": "main.plain"},
            }
        ],
    )
