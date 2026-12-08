# conformance tests of tree-questions:specification-assembly
import pytest
from plain_parser import plain_spec as ps
from plain_parser.exceptions import InvalidFridArgument, PlainSyntaxError

IMPL = "- :Implementation: is built from this module alone."
EP = ":Implementation: has an entry point."


def _tree(**kw):
    t = {"definitions": [], "implementation reqs": [], "test reqs": [], "functional specs": []}
    t.update(kw)
    for f in t["functional specs"]:
        f.setdefault("linked_resources", [])
        f.setdefault("conformance_tests", [])
        f.setdefault("acceptance_tests", [])
        for s in f["conformance_tests"] + f["acceptance_tests"]:
            s.setdefault("linked_resources", [])
    return t


def _spec(tree, fid, keep=False):
    texts, cv = ps.get_specifications_for_frid(tree, fid, replace_code_variables=not keep)
    return texts, cv


def _exp(**kw):
    base = {"definitions": [], "implementation reqs": [], "test reqs": [], "functional specs": [],
            "conformance_tests": [], "acceptance_tests": []}
    base.update(kw)
    return base


# conformance scenario specifications-up-to-func-id of tree-questions:specification-assembly
def test_specifications_up_to_func_id():
    t = _tree(**{
        "implementation reqs": [{"markdown": IMPL}],
        "test reqs": [{"markdown": "- :ConformanceTests: run the build."}],
        "functional specs": [
            {"id": "alpha", "markdown": ":Implementation: does alpha."},
            {"id": "beta", "markdown": ":Implementation: does beta.",
             "conformance_tests": [{"id": "beta-runs", "text": "It does beta."}],
             "acceptance_tests": [{"id": "beta-fails", "text": "It fails beta."}]},
            {"id": "gamma", "markdown": ":Implementation: does gamma."}]})
    texts, cv = _spec(t, "beta")
    exp = _exp(**{"implementation reqs": [IMPL], "test reqs": ["- :ConformanceTests: run the build."],
                  "functional specs": [":Implementation: does alpha.", ":Implementation: does beta."],
                  "conformance_tests": [{"id": "beta-runs", "text": "It does beta."}],
                  "acceptance_tests": [{"id": "beta-fails", "text": "It fails beta."}]})
    assert texts == exp, f"expected {exp!r}, got {texts!r}"
    assert cv is None


# conformance scenario code-variables-replaced of tree-questions:specification-assembly
def test_code_variables_replaced():
    t = _tree(**{
        "implementation reqs": [
            {"markdown": IMPL},
            {"markdown": "- The entry file is {{ main_file }}.",
             "code_variables": [{"name": "main_file", "value": "a.py"}]}],
        "functional specs": [
            {"id": "entry-point", "markdown": EP},
            {"id": "second", "markdown": ":Implementation: uses {{ main_file }} and {{ folder }}.",
             "code_variables": [{"name": "main_file", "value": "a.py"}, {"name": "folder", "value": "src"}],
             "conformance_tests": [{"id": "uses", "text": "It uses {{ folder }}.",
                                    "code_variables": [{"name": "folder", "value": "src"}]}]}]})
    cvs = {"main_file": "a.py", "folder": "src"}
    texts, cv = _spec(t, "second")
    exp = _exp(**{"implementation reqs": [IMPL, "- The entry file is a.py."],
                  "functional specs": [EP, ":Implementation: uses a.py and src."],
                  "conformance_tests": [{"id": "uses", "text": "It uses src."}]})
    assert texts == exp, f"expected {exp!r}, got {texts!r}"
    assert cv == cvs
    texts, cv = _spec(t, "second", keep=True)
    exp = _exp(**{"implementation reqs": [IMPL, "- The entry file is {{ main_file }}."],
                  "functional specs": [EP, ":Implementation: uses {{ main_file }} and {{ folder }}."],
                  "conformance_tests": [{"id": "uses", "text": "It uses {{ folder }}."}]})
    assert texts == exp, f"expected {exp!r}, got {texts!r}"
    assert cv == cvs


# conformance scenario code-variable-two-values of tree-questions:specification-assembly
def test_code_variable_two_values():
    t = _tree(**{
        "implementation reqs": [{"markdown": "- The entry file is {{ main_file }}.",
                                 "code_variables": [{"name": "main_file", "value": "a.py"}]}],
        "functional specs": [
            {"id": "entry-point", "markdown": EP},
            {"id": "second", "markdown": ":Implementation: uses {{ main_file }}.",
             "code_variables": [{"name": "main_file", "value": "b.py"}]}]})
    with pytest.raises(PlainSyntaxError) as e:
        _spec(t, "second")
    assert (e.value.name, e.value.fields) == (
        "code-variable-with-two-values",
        {"name": "main_file", "first_value": "a.py", "second_value": "b.py"})
    texts, cv = _spec(t, "entry-point")
    exp = _exp(**{"implementation reqs": ["- The entry file is a.py."], "functional specs": [EP]})
    assert texts == exp, f"expected {exp!r}, got {texts!r}"
    assert cv == {"main_file": "a.py"}


# conformance scenario scenario-value-differs of tree-questions:specification-assembly
def test_scenario_value_differs():
    t = _tree(**{
        "implementation reqs": [{"markdown": "- The entry file is {{ main_file }}.",
                                 "code_variables": [{"name": "main_file", "value": "a.py"}]}],
        "functional specs": [
            {"id": "entry-point", "markdown": EP,
             "conformance_tests": [{"id": "runs", "text": "It runs {{ main_file }}.",
                                    "code_variables": [{"name": "main_file", "value": "b.py"}]}]}]})
    with pytest.raises(PlainSyntaxError) as e:
        _spec(t, "entry-point")
    assert (e.value.name, e.value.fields) == (
        "code-variable-with-two-values",
        {"name": "main_file", "first_value": "a.py", "second_value": "b.py"})


# conformance scenario unknown-func-id of tree-questions:specification-assembly
def test_unknown_func_id():
    t = _tree(**{"functional specs": [{"id": "entry-point", "markdown": EP}]})
    with pytest.raises(InvalidFridArgument) as e:
        _spec(t, "exit-point")
    assert (e.value.name, e.value.fields) == ("func-id-not-found", {"func_id": "exit-point"})
