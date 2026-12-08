# conformance tests of concepts:cycle-order
from plain_parser import read_project

TAIL = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


def _run(tmp_path, defs):
    text = "***definitions***\n\n" + "\n".join(f"- {d}\n" for d in defs) + "\n" + TAIL
    (tmp_path / "main.plain").write_text(text)
    res = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)
    return [(f.name, f.fields, f.about) for f in res.findings]


# conformance scenario eleven-cycles-show-ten of concepts:cycle-order
def test_eleven_cycles_show_ten(tmp_path):
    steps = ", ".join(f":Step{i}:" for i in range(1, 12))
    defs = [f":Hub: uses {steps}."] + [f":Step{i}: returns to :Hub:." for i in range(1, 12)]
    got = _run(tmp_path, defs)
    exp = [("circular-definitions",
            {"count": 11, "cycles": [f":Hub: -> :Step{i}: -> :Hub:" for i in range(1, 11)]},
            {"file": "main.plain"})]
    assert got == exp, f"expected {exp}, got {got}"


# conformance scenario first-ten-of-many-cycles of concepts:cycle-order
def test_first_ten_of_many_cycles(tmp_path):
    defs = [":Alpha: uses :Beta:, :Gamma:, :Delta:.",
            ":Beta: uses :Alpha:, :Gamma:, :Delta:.",
            ":Gamma: uses :Alpha:, :Beta:, :Delta:.",
            ":Delta: uses :Alpha:, :Beta:, :Gamma:."]
    got = _run(tmp_path, defs)
    A, B, G, D = ":Alpha:", ":Beta:", ":Gamma:", ":Delta:"
    cyc = [f"{A} -> {B} -> {A}", f"{A} -> {G} -> {A}", f"{A} -> {D} -> {A}",
           f"{A} -> {B} -> {G} -> {A}", f"{A} -> {G} -> {B} -> {A}",
           f"{A} -> {D} -> {B} -> {A}", f"{A} -> {D} -> {G} -> {A}",
           f"{A} -> {B} -> {D} -> {G} -> {A}", f"{A} -> {G} -> {D} -> {B} -> {A}",
           f"{A} -> {D} -> {B} -> {G} -> {A}"]
    exp = [("circular-definitions", {"count": 11, "cycles": cyc}, {"file": "main.plain"})]
    assert got == exp, f"expected {exp}, got {got}"
    assert f"{A} -> {B} -> {D} -> {A}" not in got[0][1]["cycles"]
