# conformance tests of chain:chain-module-imports
from plain_parser import read_project

MAIN = """---
import:
  - shared
requires:
  - base
---
***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""
BASE = """---
import:
  - shared
---
***implementation reqs***

- :Implementation: follows the base rule.

***functional specs***

# base-step
:Implementation: does the base step.
"""
SHARED = """***implementation reqs***

- :Implementation: follows the shared rule.
"""


# conformance scenario imports-in-every-chain-module of chain:chain-module-imports
def test_imports_in_every_chain_module(tmp_path):
    (tmp_path / "main.plain").write_text(MAIN)
    (tmp_path / "base.plain").write_text(BASE)
    (tmp_path / "shared.plain").write_text(SHARED)
    res = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)
    assert res.findings == [], res.findings
    got = [
        (m["name"], [i["markdown"] for i in m["tree"]["implementation reqs"]])
        for m in res.modules
    ]
    assert got == [
        ("base", ["- :Implementation: follows the shared rule.", "- :Implementation: follows the base rule."]),
        ("main", ["- :Implementation: follows the shared rule.", "- :Implementation: is built from this module alone."]),
    ], got
