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

def read_module(path: str, text: str, template_dirs: list[str]) -> ModuleResult: ...
def read_test_file(path: str, text: str, template_dirs: list[str]) -> TestFileResult: ...
def read_project(
    path: str,
    template_dirs: list[str],
    tests_folders: list[str],
    require_test_files: bool,
    load_linked_files: bool,
) -> ProjectResult: ...
