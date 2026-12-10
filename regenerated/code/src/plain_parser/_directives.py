"""The `import`, `requires`, `exported_concepts` and `required_concepts` values of a frontmatter."""

from __future__ import annotations

from typing import Any

from plain_parser._messages import make_finding
from plain_parser._types import Finding

CONCEPT_DIRECTIVES = ("exported_concepts", "required_concepts")
MODULE_DIRECTIVES = ("import", "requires")


def read_directives(frontmatter: dict[str, Any], path: str) -> tuple[dict[str, list[Any]], list[Finding]]:
    """The entries each directive key of a frontmatter holds, and the finding of each faulty key.

    A key whose value is an empty text or an empty list is absent, and a faulty key gives no entries."""
    about = {"file": path}
    directives: dict[str, list[Any]] = {}
    findings: list[Finding] = []
    for key in CONCEPT_DIRECTIVES + MODULE_DIRECTIVES:
        value = frontmatter.get(key)
        if value is None or value == "" or value == []:
            continue
        entries = [value] if isinstance(value, str) else value
        if not isinstance(entries, list):
            findings.append(make_finding("frontmatter-value-not-list", {"directive": key}, about))
        elif key in CONCEPT_DIRECTIVES:
            if all(isinstance(entry, (str, dict)) for entry in entries):
                directives[key] = entries
            else:
                findings.append(make_finding("concept-list-item-not-text-or-mapping", {"directive": key}, about))
        elif all(isinstance(entry, str) and entry != "" for entry in entries):
            directives[key] = entries
        else:
            findings.append(make_finding("import-or-requires-item-not-module-name", {"directive": key}, about))
    return directives, findings
