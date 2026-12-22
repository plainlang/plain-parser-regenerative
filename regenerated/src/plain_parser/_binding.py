"""The test plain files of a project: found under the tests folders, read, bound to functionalities and checked."""

from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any

from plain_parser._concept_tokens import PREDEFINED_CONCEPTS, tokens_of
from plain_parser._concepts import Entry, concepts_of
from plain_parser._links import LinkSite, ResourceMap
from plain_parser._messages import make_finding
from plain_parser._structure import DEFINITIONS, FUNCTIONAL_SPECS
from plain_parser._testfile import ACCEPTANCE, CONFORMANCE, read_test_file_detail
from plain_parser._text import base64_blob_lengths
from plain_parser._types import Finding

SCENARIO_LIST = {CONFORMANCE: "conformance_tests", ACCEPTANCE: "acceptance_tests"}


def discover(tests_folders: list[str], entry_dir: str) -> list[tuple[str, str]]:
    """The `.plain` files under the tests folders: their paths and their names relative to the entry module's directory.

    A folder is walked folder by folder in the order given; in each directory its files come ahead of its
    subdirectories, both by name. A symlink to a directory inside a folder is not followed."""
    found: list[tuple[str, str]] = []

    def walk(directory: str) -> None:
        names = sorted(os.listdir(directory))
        for name in names:
            path = os.path.join(directory, name)
            if name.endswith(".plain") and os.path.isfile(path):
                found.append((path, os.path.relpath(path, entry_dir or ".").replace(os.sep, "/")))
        for name in names:
            path = os.path.join(directory, name)
            if os.path.isdir(path) and not os.path.islink(path):
                walk(path)

    for folder in tests_folders:
        if folder and os.path.isdir(folder):
            walk(folder)
    return found


def bind_test_files(
    reader: Any,
    entries: dict[str, dict[str, list[Entry]]],
    files: list[tuple[str, str]],
    resources: ResourceMap,
) -> tuple[list[dict[str, str]], list[Finding], set[tuple[str, str]]]:
    """Read each test plain file, bind it to its functionality, add its scenarios there and check them.

    Gives the files bound, the findings and the functionalities that have a test plain file."""
    findings: list[Finding] = []
    test_files: list[dict[str, str]] = []
    bound: set[tuple[str, str]] = set()
    chain = set(reader.chain)
    first_files: dict[tuple[str, str], dict[str, str]] = {}

    for path, name in files:
        try:
            text = Path(path).read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            findings.append(make_finding("file-not-utf8", {}, {"file": name}))
            continue
        for length in base64_blob_lengths(text.replace("\r\n", "\n").replace("\r", "\n")):
            findings.append(make_finding("base64-data-in-plain-file", {"length": length}, {"file": name}))
        detail = read_test_file_detail(name, text, reader.template_dirs, lambda module, func_id: module in chain)
        result = detail.result
        findings.extend(result.findings)
        module, func_id = result.module, result.func_id
        if module is None or func_id is None or module not in chain or reader.walk_fault:
            continue
        module_entries = entries.get(module)
        if module_entries is None:
            continue
        functionality = next((entry for entry in module_entries.get(FUNCTIONAL_SPECS, []) if entry.func_id == func_id), None)
        if functionality is None:
            findings.append(
                make_finding(
                    "test-file-for-missing-functionality",
                    {"file": name, "module": module, "func_id": func_id},
                    {"file": name},
                )
            )
        else:
            test_files.append({"name": name, "module": module, "func_id": func_id})
            bound.add((module, func_id))

        defined = {
            concept for entry in module_entries.get(DEFINITIONS, []) for concept in concepts_of(entry).defined
        }
        skip_concepts = reader.unmerged_import(module)
        known = first_files.setdefault((module, func_id), {})
        scenarios = {
            (section, scenario["id"]): scenario
            for section, found in ((CONFORMANCE, result.conformance_tests), (ACCEPTANCE, result.acceptance_tests))
            for scenario in found or []
        }
        for scenario_detail in detail.scenarios:
            about = {"file": name, "section": scenario_detail.section, "scenario_id": scenario_detail.id}
            scenario = scenarios.get((scenario_detail.section, scenario_detail.id))
            if functionality is not None and scenario is not None:
                if scenario_detail.id in known:
                    findings.append(
                        make_finding(
                            "duplicate-scenario-id-across-files",
                            {"module": module, "func_id": func_id, "first_file": known[scenario_detail.id]},
                            about,
                            scenario_detail.line,
                        )
                    )
                else:
                    known[scenario_detail.id] = name
                    functionality.item[SCENARIO_LIST[scenario_detail.section]].append(copy.deepcopy(scenario))
            if not skip_concepts:
                reported: list[str] = []
                for token in tokens_of(scenario_detail.text):
                    if token not in defined and token not in PREDEFINED_CONCEPTS and token not in reported:
                        reported.append(token)
                        findings.append(
                            make_finding(
                                "undefined-concept-in-scenario",
                                {"concept": token, "module": module},
                                about,
                                scenario_detail.line,
                            )
                        )
            for link in scenario_detail.links:
                resources.check_scenario_link(
                    LinkSite(link.record, link.record.text, link.record.target, link.line, about, name, scenario_detail.id)
                )
    return test_files, findings, bound
