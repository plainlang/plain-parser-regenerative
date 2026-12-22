"""The result types of plain_parser, as plain_parser.pyi pins them."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class Finding:
    name: str
    fields: dict[str, Any]
    about: dict[str, Any]
    message: str
    line: int | None


@dataclass
class ModuleResult:
    name: str
    frontmatter: dict[str, Any] | None
    text: str | None
    included_templates: dict[str, str] | None
    code_variables: list[dict[str, Any]] | None
    tree: dict[str, Any] | None
    findings: list[Finding]


@dataclass
class TestFileResult:
    __test__ = False

    module: str | None
    func_id: str | None
    conformance_tests: list[dict[str, Any]] | None
    acceptance_tests: list[dict[str, Any]] | None
    findings: list[Finding]


@dataclass
class ProjectResult:
    modules: list[dict[str, Any]] | None
    test_files: list[dict[str, Any]] | None
    resources: dict[str, dict[str, str]] | None
    findings: list[Finding]
