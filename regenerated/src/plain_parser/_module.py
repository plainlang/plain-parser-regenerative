"""Reading one plain module."""

from __future__ import annotations

from plain_parser._directives import read_directives
from plain_parser._items import concept_list_findings
from plain_parser._messages import make_finding
from plain_parser._placeholders import Placeholders
from plain_parser._structure import Lines, read_structure, test_section_findings
from plain_parser._text import base64_findings, liquid_findings, read_text
from plain_parser._types import Finding, ModuleResult


def module_name(path: str) -> str:
    """The name of a module: its file name without `.plain` and without the directories of its path."""
    name = path.replace("\\", "/").rsplit("/", 1)[-1]
    return name[: -len(".plain")] if name.endswith(".plain") else name


def read_module(path: str, text: str, template_dirs: list[str]) -> ModuleResult:
    return read_module_lines(path, text, template_dirs)[0]


def read_module_lines(path: str, text: str, template_dirs: list[str]) -> tuple[ModuleResult, Lines]:
    """Read a module, and give with it the file line each item of each section of its tree starts on."""
    about = {"file": path}
    template_name = path[: -len(".plain")] if path.endswith(".plain") else path
    read = read_text(text, template_dirs, template_name)

    findings: list[Finding] = base64_findings(read, path)
    frontmatter: dict | None = {}
    if read.frontmatter is not None:
        frontmatter = read.frontmatter.mapping
        if read.frontmatter.yaml_error is not None:
            findings.append(make_finding("frontmatter-not-yaml", {"yaml_error": read.frontmatter.yaml_error}, about))
        if read.frontmatter.not_mapping:
            findings.append(make_finding("frontmatter-not-mapping", {}, about))
    if frontmatter:
        findings.extend(read_directives(frontmatter, path)[1])
        findings.extend(concept_list_findings(frontmatter, path))
    findings.extend(liquid_findings(read, path))

    tree = None
    lines = Lines()
    rendered = read.liquid
    if rendered.text is not None:
        placeholders = Placeholders(rendered.code_variables)
        guard = test_section_findings(path, rendered.text, rendered.origins, placeholders)
        if guard:
            findings.extend(guard)
        else:
            structure_findings, tree, lines = read_structure(path, rendered.text, rendered.origins, placeholders)
            findings.extend(structure_findings)

    result = ModuleResult(
        name=module_name(path),
        frontmatter=frontmatter,
        text=rendered.text,
        included_templates=rendered.included,
        code_variables=rendered.code_variables if rendered.text is not None else None,
        tree=tree,
        findings=findings,
    )
    return result, lines
