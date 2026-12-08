# conformance tests of chain:exported-received-concept
from plain_parser import read_project

MAIN = (
    "---\nrequires:\n  - base\nexported_concepts:\n  - \":Task:\"\n---\n"
    "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
    "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
)
BASE = (
    "---\nexported_concepts:\n  - \":Task:\"\n---\n***definitions***\n\n- :Task: is a unit of work.\n\n"
    "***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
    "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n"
)


# conformance scenario export-received of chain:exported-received-concept
def test_export_received(tmp_path):
    (tmp_path / "main.plain").write_text(MAIN)
    (tmp_path / "base.plain").write_text(BASE)
    res = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)
    got = sorted(((f.name, f.fields, f.about) for f in res.findings), key=repr)
    exp = [("undefined-concept-exported", {"concept": ":Task:"}, {"file": "main.plain"})]
    assert got == exp, (exp, got)
