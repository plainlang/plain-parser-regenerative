"""Questions of a section tree: its func-ids, the texts that specify one, and the files it links."""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any, Final

from plain_parser._concept_tokens import with_values
from plain_parser.exceptions import InvalidFridArgument, PlainSyntaxError

DEFINITIONS: Final = "definitions"
NON_FUNCTIONAL_REQUIREMENTS: Final = "implementation reqs"
TEST_REQUIREMENTS: Final = "test reqs"
FUNCTIONAL_REQUIREMENTS: Final = "functional specs"
CONFORMANCE_TESTS: Final = "conformance_tests"
ACCEPTANCE_TESTS: Final = "acceptance_tests"

_SECTIONS = (DEFINITIONS, NON_FUNCTIONAL_REQUIREMENTS, TEST_REQUIREMENTS, FUNCTIONAL_REQUIREMENTS)
_SCENARIO_LISTS = (CONFORMANCE_TESTS, ACCEPTANCE_TESTS)
_FUNC_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def _functionalities(tree: dict[str, Any]) -> list[dict[str, Any]]:
    return list(tree.get(FUNCTIONAL_REQUIREMENTS) or [])


def _ids(tree: dict[str, Any]) -> list[str]:
    return [entry["id"] for entry in _functionalities(tree)]


def _position(tree: dict[str, Any], func_id: str) -> int:
    ids = _ids(tree)
    if func_id not in ids:
        raise InvalidFridArgument("func-id-not-found", {"func_id": func_id})
    return ids.index(func_id)


def get_frids(tree: dict[str, Any]) -> Iterator[str]:
    """The func-ids of the tree, in module order."""
    return iter(_ids(tree))


def get_first_frid(tree: dict[str, Any]) -> str | None:
    ids = _ids(tree)
    return ids[0] if ids else None


def get_next_frid(tree: dict[str, Any], func_id: str) -> str | None:
    position = _position(tree, func_id)
    ids = _ids(tree)
    return ids[position + 1] if position + 1 < len(ids) else None


def get_previous_frid(tree: dict[str, Any], func_id: str) -> str | None:
    position = _position(tree, func_id)
    return _ids(tree)[position - 1] if position > 0 else None


def get_frids_before(tree: dict[str, Any], func_id: str) -> list[str]:
    return _ids(tree)[: _position(tree, func_id)]


def get_frids_range(tree: dict[str, Any], start: str, end: str | None = None) -> list[str]:
    """The func-ids from `start` through `end`, both included, or through the last one when there is no end."""
    ids = _ids(tree)
    if start not in ids:
        raise InvalidFridArgument("range-start-not-found", {"start": start, "func_ids": ids})
    if end is None:
        return ids[ids.index(start) :]
    if end not in ids:
        raise InvalidFridArgument("range-end-not-found", {"end": end, "func_ids": ids})
    if ids.index(end) < ids.index(start):
        raise InvalidFridArgument("range-start-after-end", {"start": start, "end": end})
    return ids[ids.index(start) : ids.index(end) + 1]


def is_semantic_id(text: str) -> bool:
    """Whether the text is a func-id."""
    return _FUNC_ID.fullmatch(text) is not None


def get_specifications_for_frid(
    tree: dict[str, Any], func_id: str, replace_code_variables: bool = True
) -> tuple[dict[str, Any], dict[str, str] | None]:
    """The texts that specify a func-id, and the value of each code variable they record.

    The texts are the items of the list sections, the functionalities up to and including the func-id, and the
    scenarios of the func-id."""
    position = _position(tree, func_id)
    functionalities = _functionalities(tree)[: position + 1]
    scenarios = {name: list(functionalities[-1].get(name) or []) for name in _SCENARIO_LISTS}

    specifications: dict[str, Any] = {}
    recorded: dict[str, str] = {}

    def note(entry: dict[str, Any]) -> None:
        for variable in entry.get("code_variables") or []:
            name, value = variable["name"], str(variable["value"])
            first = recorded.setdefault(name, value)
            if first != value:
                raise PlainSyntaxError(
                    "code-variable-with-two-values", {"name": name, "first_value": first, "second_value": value}
                )

    def text_of(entry: dict[str, Any], key: str) -> str:
        return with_values(entry, key) if replace_code_variables else entry.get(key, "")

    for section in _SECTIONS:
        entries = functionalities if section == FUNCTIONAL_REQUIREMENTS else list(tree.get(section) or [])
        specifications[section] = []
        for entry in entries:
            note(entry)
            specifications[section].append(text_of(entry, "markdown"))
    for name in _SCENARIO_LISTS:
        specifications[name] = []
        for scenario in scenarios[name]:
            note(scenario)
            specifications[name].append({"id": scenario["id"], "text": text_of(scenario, "text")})
    return specifications, (recorded or None)


def collect_linked_resources(
    tree: dict[str, Any],
    sections: list[str] | None = None,
    include_scenarios: bool = False,
    func_id: str | None = None,
) -> list[dict[str, Any]]:
    """One entry per distinct linked resource of the tree, with the section name of each place it appears in."""
    if func_id is not None:
        _position(tree, func_id)
    entries: dict[tuple[str, str], dict[str, Any]] = {}
    target_of_text: dict[str, str] = {}
    text_of_target: dict[str, str] = {}

    def visit(links: list[dict[str, str]] | None, section: str) -> None:
        for link in links or []:
            text, target = link["text"], link["target"]
            if text in target_of_text and target_of_text[text] != target:
                raise PlainSyntaxError("same-link-text-for-two-files", {"text": text, "target": target})
            if target in text_of_target and text_of_target[target] != text:
                raise PlainSyntaxError("same-file-under-two-link-texts", {"text": text, "target": target})
            target_of_text[text], text_of_target[target] = target, text
            entry = entries.setdefault((text, target), {"text": text, "target": target, "sections": []})
            entry["sections"].append(section)

    for section in _SECTIONS:
        if sections is not None and section not in sections:
            continue
        if section != FUNCTIONAL_REQUIREMENTS:
            for item in tree.get(section) or []:
                visit(item.get("linked_resources"), section)
            continue
        for functionality in _functionalities(tree):
            visit(functionality.get("linked_resources"), section)
            if include_scenarios and (func_id is None or functionality["id"] == func_id):
                for name in _SCENARIO_LISTS:
                    for scenario in functionality.get(name) or []:
                        visit(scenario.get("linked_resources"), section)
            if functionality["id"] == func_id:
                break
    return [entries[key] for key in sorted(entries, key=lambda key: key[0])]
