import pytest

from plain_parser import liquid_templates
from plain_parser.exceptions import InvalidLiquidVariableName, PlainSyntaxError


def render(tmp_path, text):
    return liquid_templates.render(text, [str(tmp_path)], "module 'app'")


def test_loop_and_condition(tmp_path):
    text = "{% for n in (1..3) %}{{ n }}{% unless forloop.last %},{% endunless %}{% endfor %}"
    assert render(tmp_path, text)[0] == "1,2,3"


def test_line_count_is_kept_for_an_assign_line(tmp_path):
    assert render(tmp_path, "{% assign a = 1 %}\nline {{ a }}\n")[0] == "\nline 1\n"


def test_include_keeps_the_outer_variables_and_indents(tmp_path):
    (tmp_path / "t.plain").write_text("a {{ x }}\nb {{ y }}\n\nc\n")
    text = '{% assign y = "2" %}- item\n    {% include "t.plain", x: "1" %}\n- end'
    assert render(tmp_path, text)[0] == "- item\n    a 1\n    b 2\n\n    c\n- end"


def test_code_variable_with_a_later_filter(tmp_path):
    (tmp_path / "t.plain").write_text('{{ name | code_variable | prohibited_chars: "/" }} and {{ name | code_variable }}')
    rendered, variables = render(tmp_path, '{% include "t.plain", name: "a.txt" %}')
    text, found = variables.restore(rendered)
    assert text == "{{ name }} and {{ name }}"
    assert found == [{"name": "name", "value": "a.txt"}]
    with pytest.raises(InvalidLiquidVariableName):
        render(tmp_path, '{% include "t.plain", name: "a/b" %}')


def test_comment_line_is_not_rendered(tmp_path):
    assert render(tmp_path, "a\n  > {{ nothing }}\nb")[0] == "a\n>\nb"


def test_missing_template(tmp_path):
    with pytest.raises(liquid_templates.TemplateDoesNotExistError, match="nope.plain"):
        render(tmp_path, '{% include "nope.plain" %}')


@pytest.mark.parametrize("text", ["{{ a", "{% bogus %}", "{{ a }}", "{% if %}x{% endif %}"])
def test_liquid_errors_are_plain_syntax_errors(tmp_path, text):
    with pytest.raises(PlainSyntaxError, match="module 'app'"):
        render(tmp_path, text)


def test_raw_block_stays_as_written(tmp_path):
    text = "{% raw %}{{ name | code_variable }} and {% include \"x\" %}{% endraw %}"
    assert render(tmp_path, text)[0] == '{{ name | code_variable }} and {% include "x" %}'
