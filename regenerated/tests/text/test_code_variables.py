"""Conformance tests of the functionality code-variables."""


def test_code_variable_recorded(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED + '\n{% assign name = "Main" %}\nThe class is named {{ name | code_variable }}.\n'
    )
    scenario.check_code_variables(result, [{"name": "name", "value": "Main"}])
    scenario.check_findings(result, [])


def test_value_as_liquid_prints_it(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED + "\n{% assign parts = true %}\nIt is {{ parts | code_variable }}.\n"
    )
    scenario.check_code_variables(result, [{"name": "parts", "value": "true"}])
    scenario.check_findings(result, [])


def test_included_code_variables_recorded(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED + (
        'The entry file is {% include "entry.liquid", lang: "python", main_file: "app.py", folder: "src" %}.\n'
    ))
    scenario.write("entry.liquid", "{{ main_file | code_variable }} in {{ folder | code_variable }}\n")
    result = scenario.read()
    scenario.check_code_variables(
        result, [{"name": "main_file", "value": "app.py"}, {"name": "folder", "value": "src"}]
    )
    scenario.check_findings(result, [])


def test_other_uses_record_nothing(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED
        + "\n"
        + '{% assign f = "app.py" %}\n'
        + "{% assign x = f | code_variable %}\n"
        + '{% assign parts = "app.py,b.py" | split: "," %}\n'
        + '{% assign quoted = "{{ f | code_variable }}" %}\n'
        + 'Literal {{ "lit.py" | code_variable }}.\n'
        + "Upper {{ f | upcase | code_variable }}.\n"
        + "After {{ f | code_variable | upcase }}.\n"
        + "Echo {% echo f | code_variable %}.\n"
        + "Assigned {{ x }}.\n"
        + "Indexed {{ parts[0] | code_variable }}.\n"
        + "Quoted {{ quoted }}.\n"
    )
    scenario.check_text(
        result,
        scenario.WELL_FORMED
        + "\n\n\n\n\n"
        + "Literal lit.py.\n"
        + "Upper APP.PY.\n"
        + "After APP.PY.\n"
        + "Echo app.py.\n"
        + "Assigned app.py.\n"
        + "Indexed app.py.\n"
        + "Quoted {{ f | code_variable }}.\n",
    )
    scenario.check_findings(result, [])


def test_code_variable_in_raw_kept(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED
        + "\n"
        + '{% assign f = "app.py" %}\n'
        + "{% raw %}\n"
        + "Keep {{ f | code_variable }} as written.\n"
        + "{% endraw %}\n"
    )
    scenario.check_code_variables(result, [])
    scenario.check_findings(result, [])


def test_placeholder_per_output(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED
        + '\n{% assign name = "Main" %}\nThe class {{ name | code_variable }} extends {{ name | code_variable }}.\n'
    )
    scenario.check_code_variables(result, [{"name": "name", "value": "Main"}, {"name": "name", "value": "Main"}])
    scenario.check_findings(result, [])


def test_prohibited_chars_twice_records_nothing(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED
        + '\n{% assign f = "app.py" %}\n'
        + 'Twice {{ f | prohibited_chars: "-" | prohibited_chars: " " | code_variable }}.\n'
    )
    scenario.check_text(result, scenario.WELL_FORMED + "\n\nTwice app.py.\n")
    scenario.check_findings(result, [])
