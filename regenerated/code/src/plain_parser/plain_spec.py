"""Questions of a section tree."""

import re
from collections.abc import Iterator
from typing import Any, Final

from .exceptions import InvalidFridArgument, PlainSyntaxError

DEFINITIONS: Final = "definitions"
NON_FUNCTIONAL_REQUIREMENTS: Final = "implementation reqs"
TEST_REQUIREMENTS: Final = "test reqs"
FUNCTIONAL_REQUIREMENTS: Final = "functional specs"
CONFORMANCE_TESTS: Final = "conformance_tests"
ACCEPTANCE_TESTS: Final = "acceptance_tests"

_FUNC_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def _ids(tree: dict[str, Any]) -> list[str]:
    return [f["id"] for f in tree.get(FUNCTIONAL_REQUIREMENTS) or []]


def get_frids(tree: dict[str, Any]) -> Iterator[str]:
    yield from _ids(tree)


def get_first_frid(tree: dict[str, Any]) -> str | None:
    ids = _ids(tree)
    return ids[0] if ids else None


def _index(ids: list[str], func_id: str) -> int:
    if func_id not in ids:
        raise InvalidFridArgument("func-id-not-found", func_id=func_id)
    return ids.index(func_id)


def get_next_frid(tree: dict[str, Any], func_id: str) -> str | None:
    ids = _ids(tree)
    i = _index(ids, func_id)
    return ids[i + 1] if i + 1 < len(ids) else None


def get_previous_frid(tree: dict[str, Any], func_id: str) -> str | None:
    ids = _ids(tree)
    i = _index(ids, func_id)
    return ids[i - 1] if i > 0 else None


def get_frids_before(tree: dict[str, Any], func_id: str) -> list[str]:
    ids = _ids(tree)
    return ids[: _index(ids, func_id)]


def get_frids_range(
    tree: dict[str, Any], start: str, end: str | None = None
) -> list[str]:
    ids = _ids(tree)
    if start not in ids:
        raise InvalidFridArgument("range-start-not-found", start=start, func_ids=ids)
    if end is not None and end not in ids:
        raise InvalidFridArgument("range-end-not-found", end=end, func_ids=ids)
    a = ids.index(start)
    if end is None:
        return ids[a:]
    b = ids.index(end)
    if b < a:
        raise InvalidFridArgument("range-start-after-end", start=start, end=end)
    return ids[a : b + 1]


def is_semantic_id(text: str) -> bool:
    return isinstance(text, str) and _FUNC_ID.fullmatch(text) is not None


def get_specifications_for_frid(
    tree: dict[str, Any], func_id: str, replace_code_variables: bool = True
) -> tuple[dict[str, Any], dict[str, str] | None]:
    ids = _ids(tree)
    last = _index(ids, func_id)
    func_items = (tree.get(FUNCTIONAL_REQUIREMENTS) or [])[: last + 1]
    target = func_items[last]
    values: dict[str, str] = {}

    def text_of(entry: dict[str, Any], key: str) -> str:
        text = entry[key]
        for cv in entry.get("code_variables") or []:
            name, value = cv["name"], cv["value"]
            value = value if isinstance(value, str) else str(value)
            if name in values and values[name] != value:
                raise PlainSyntaxError(
                    "code-variable-with-two-values",
                    name=name,
                    first_value=values[name],
                    second_value=value,
                )
            values[name] = value
        if replace_code_variables:
            for cv in entry.get("code_variables") or []:
                v = cv["value"]
                text = text.replace(
                    "{{ " + cv["name"] + " }}", v if isinstance(v, str) else str(v)
                )
        return text

    result: dict[str, Any] = {}
    for section in (DEFINITIONS, NON_FUNCTIONAL_REQUIREMENTS, TEST_REQUIREMENTS):
        result[section] = [text_of(i, "markdown") for i in tree.get(section) or []]
    result[FUNCTIONAL_REQUIREMENTS] = [text_of(i, "markdown") for i in func_items]
    for key in (CONFORMANCE_TESTS, ACCEPTANCE_TESTS):
        result[key] = [
            {"id": s["id"], "text": text_of(s, "text")} for s in target.get(key) or []
        ]
    return result, (values or None)


def collect_linked_resources(
    tree: dict[str, Any],
    sections: list[str] | None = None,
    include_scenarios: bool = False,
    func_id: str | None = None,
) -> list[dict[str, Any]]:
    func_items = tree.get(FUNCTIONAL_REQUIREMENTS) or []
    if func_id is not None:
        ids = _ids(tree)
        func_items = func_items[: _index(ids, func_id) + 1]
    entries: dict[tuple[str, str], dict[str, Any]] = {}
    by_text: dict[str, str] = {}
    by_target: dict[str, str] = {}

    def visit(links: list[dict[str, Any]], section: str) -> None:
        for link in links:
            text, target = link["text"], link["target"]
            if text in by_text and by_text[text] != target:
                raise PlainSyntaxError(
                    "same-link-text-for-two-files", target=target, text=text
                )
            if target in by_target and by_target[target] != text:
                raise PlainSyntaxError(
                    "same-file-under-two-link-texts", text=text, target=target
                )
            by_text[text] = target
            by_target[target] = text
            entry = entries.setdefault(
                (text, target), {"text": text, "target": target, "sections": []}
            )
            entry["sections"].append(section)

    for section in (DEFINITIONS, NON_FUNCTIONAL_REQUIREMENTS, TEST_REQUIREMENTS):
        if sections is None or section in sections:
            for item in tree.get(section) or []:
                visit(item.get("linked_resources") or [], section)
    if sections is None or FUNCTIONAL_REQUIREMENTS in sections:
        for item in func_items:
            visit(item.get("linked_resources") or [], FUNCTIONAL_REQUIREMENTS)
            if include_scenarios and (func_id is None or item["id"] == func_id):
                for key in (CONFORMANCE_TESTS, ACCEPTANCE_TESTS):
                    for s in item.get(key) or []:
                        visit(s.get("linked_resources") or [], FUNCTIONAL_REQUIREMENTS)
    return sorted(entries.values(), key=lambda e: e["text"])
