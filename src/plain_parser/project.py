"""Reads a project: the modules of a base chain and the test plain files of their functionalities."""

import os
from dataclasses import dataclass, field

from plain_parser import concept_utils, plain_file, plain_spec, test_plain_file
from plain_parser.exceptions import MissingTestPlainFileError, PlainSyntaxError


@dataclass
class ProjectTestPlainFile:
    path: str
    name: str
    parsed: test_plain_file.TestPlainFile


@dataclass
class Project:
    chain: list[tuple[str, dict]]
    test_plain_files: list[ProjectTestPlainFile] = field(default_factory=list)


def find_test_plain_files(tests_folders: list[str]) -> list[str]:
    """The path of every plain file under the tests folders: folder by folder, in path order."""
    paths = []
    for folder in tests_folders:
        found = []
        for directory, _, file_names in os.walk(folder):
            for file_name in file_names:
                if file_name.endswith(plain_file.PLAIN_SOURCE_FILE_EXTENSION):
                    found.append(os.path.join(directory, file_name))
        paths.extend(sorted(found, key=lambda path: os.path.relpath(path, folder).split(os.sep)))
    return paths


def parse_project(
    plain_file_name: str, template_dirs: list[str], tests_folders: list[str], require_test_plain_files: bool
) -> Project:
    """Read the base chain of a module and add the scenarios of the test plain files to its functionalities."""
    entry = plain_file.ModuleLoader(template_dirs).load(plain_file.check_file_name(plain_file_name))
    modules = {module.name: module for module in [*entry.ancestors, entry]}
    project = Project([(module.name, module.tree) for module in modules.values()])
    entry_directory = os.path.abspath(template_dirs[0]) if template_dirs else os.getcwd()
    bound: set[tuple[str, str]] = set()

    for path in find_test_plain_files(tests_folders):
        name = os.path.relpath(os.path.abspath(path), entry_directory).replace(os.sep, "/")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        module_name, func_id, _ = test_plain_file.read_binding(text, name)
        module = modules.get(module_name)
        if module is None:
            continue
        code_variables: dict = {}
        parsed = test_plain_file.parse_test_plain_file_source(text, name, template_dirs, code_variables)
        functionality = next(
            (item for item in module.tree[plain_spec.FUNCTIONAL_REQUIREMENTS] if item["id"] == func_id), None
        )
        if functionality is None:
            raise PlainSyntaxError(
                f"Plain syntax error: Test plain file '{name}' names the functionality `{func_id}`, "
                f"which module '{module_name}' does not have."
            )
        known_concepts = set(concept_utils.collect_concepts(module.tree)[0]) | concept_utils.DEFAULT_CONCEPTS
        used_ids = {
            scenario["id"]
            for key in (plain_spec.CONFORMANCE_TESTS, plain_spec.ACCEPTANCE_TESTS)
            for scenario in functionality[key]
        }
        for key in (plain_spec.CONFORMANCE_TESTS, plain_spec.ACCEPTANCE_TESTS):
            for scenario in getattr(parsed, key):
                if scenario.id in used_ids:
                    raise PlainSyntaxError(
                        f"Plain syntax error: Test plain file '{name}' has the scenario `{scenario.id}`, and another "
                        f"test plain file of the functionality `{module_name}:{func_id}` has a scenario with this id."
                    )
                undefined = [token for token in concept_utils.find_concepts(scenario.text) if token not in known_concepts]
                if undefined:
                    raise PlainSyntaxError(
                        f"Plain syntax error: Scenario `{scenario.id}` of test plain file '{name}' uses concept(s) "
                        f"that module '{module_name}' does not define: {', '.join(undefined)}."
                    )
                functionality[key].append(scenario.to_dict())
        for variable_name, value in code_variables.items():
            variable = {"name": variable_name, "value": value}
            if variable not in functionality.setdefault("code_variables", []):
                functionality["code_variables"].append(variable)
        bound.add((module_name, func_id))
        project.test_plain_files.append(ProjectTestPlainFile(path, name, parsed))

    if require_test_plain_files:
        missing = [
            f"{module.name}:{functionality['id']}"
            for module in modules.values()
            for functionality in module.tree[plain_spec.FUNCTIONAL_REQUIREMENTS]
            if (module.name, functionality["id"]) not in bound
        ]
        if missing:
            raise MissingTestPlainFileError(
                f"Missing test plain file for the functionalit{'y' if len(missing) == 1 else 'ies'}: "
                f"{', '.join(missing)}. Each functionality needs a test plain file with the frontmatter keys "
                "`module` and `func_id`, under a tests folder."
            )
    return project
