# conformance tests of module-structure:directive-shapes
from plain_parser import read_module

BODY = (
    "***implementation reqs***\n\n"
    "- :Implementation: is built from this module alone.\n\n"
    "***functional specs***\n\n"
    "# entry-point\n:Implementation: has an entry point.\n"
)


def _found(tmp_path, fm, extra=""):
    text = "---\n" + fm + "---\n" + BODY + extra
    res = read_module(str(tmp_path / "main.plain"), text, [str(tmp_path)])
    return sorted(
        (f.name, sorted(f.fields.items()), sorted(f.about.items()))
        for f in res.findings
    )


def _fault(name, **fields):
    return (name, sorted(fields.items()), [("file", "main.plain")])


# conformance scenario empty-value-is-absent of module-structure:directive-shapes
def test_empty_value_is_absent(tmp_path):
    assert _found(tmp_path, 'requires:\nimport: []\nrequired_concepts: ""\n') == []


# conformance scenario text-and-number-values of module-structure:directive-shapes
def test_text_and_number_values(tmp_path):
    fm = 'required_concepts: ":Task:"\nimport: 5\nrequires: [7]\n'
    assert _found(tmp_path, fm) == []


# conformance scenario value-not-a-list of module-structure:directive-shapes
def test_value_not_a_list(tmp_path):
    got = _found(tmp_path, "requires:\n  base: main\n")
    assert got == [_fault("frontmatter-value-not-list", directive="requires")]


# conformance scenario entry-not-text-or-mapping of module-structure:directive-shapes
def test_entry_not_text_or_mapping(tmp_path):
    got = _found(tmp_path, "required_concepts:\n  - [a, b]\n")
    assert got == [
        _fault("concept-list-item-not-text-or-mapping", directive="required_concepts")
    ]


# conformance scenario import-entry-not-module-name of module-structure:directive-shapes
def test_import_entry_not_module_name(tmp_path):
    got = _found(tmp_path, 'import: ["", [a]]\n')
    assert got == [_fault("import-or-requires-item-not-module-name", directive="import")]


# conformance scenario each-faulty-key-reported of module-structure:directive-shapes
def test_each_faulty_key_reported(tmp_path):
    got = _found(tmp_path, "requires:\n  base: main\nexported_concepts:\n  task: main\n")
    assert got == sorted(
        [
            _fault("frontmatter-value-not-list", directive="requires"),
            _fault("frontmatter-value-not-list", directive="exported_concepts"),
        ]
    )


# conformance scenario shape-fault-and-liquid of module-structure:directive-shapes
def test_shape_fault_and_liquid(tmp_path):
    fm = "exported_concepts:\n  base: main\n"
    text = "---\n" + fm + "---\n" + BODY + "\n{{ missing }}\n"
    res = read_module(str(tmp_path / "main.plain"), text, [str(tmp_path)])
    got = []
    for f in res.findings:
        fields = dict(f.fields)
        fields.pop("engine_message", None)
        got.append((f.name, sorted(fields.items()), sorted(f.about.items())))
    assert sorted(got) == sorted(
        [
            _fault("frontmatter-value-not-list", directive="exported_concepts"),
            _fault("undefined-liquid-variable", template="main"),
        ]
    )
