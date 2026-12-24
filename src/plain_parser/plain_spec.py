"""Names of the spec tree keys, and queries on a spec tree."""

import hashlib
import json
import re
from collections.abc import Iterator

from plain_parser.exceptions import InvalidFridArgument

DEFINITIONS = "definitions"
NON_FUNCTIONAL_REQUIREMENTS = "implementation reqs"
TEST_REQUIREMENTS = "test reqs"
FUNCTIONAL_REQUIREMENTS = "functional specs"

CONFORMANCE_TESTS = "conformance_tests"
ACCEPTANCE_TESTS = "acceptance_tests"

CONFORMANCE_TESTS_SECTION = "conformance tests"
ACCEPTANCE_TESTS_SECTION = "acceptance tests"

LIST_SECTIONS = [DEFINITIONS, NON_FUNCTIONAL_REQUIREMENTS, TEST_REQUIREMENTS]
SECTIONS = [*LIST_SECTIONS, FUNCTIONAL_REQUIREMENTS]


_FUNC_ID_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_PLACEHOLDER_PATTERN = re.compile(r"\{\{ ([A-Za-z_][A-Za-z0-9_]*) \}\}")


def is_semantic_id(text: str) -> bool:
    """True when the text is a func-id: lowercase letters and digits, with single hyphens between them."""
    return isinstance(text, str) and _FUNC_ID_PATTERN.fullmatch(text) is not None


def get_frids(plain_source_tree: dict) -> Iterator[str]:
    """The func-ids of the functionalities of a tree, in file order."""
    for functionality in plain_source_tree.get(FUNCTIONAL_REQUIREMENTS) or []:
        yield functionality["id"]


def get_first_frid(plain_source_tree: dict) -> str | None:
    return next(get_frids(plain_source_tree), None)


def _position(plain_source_tree: dict, frid: str) -> tuple[list[str], int]:
    frids = list(get_frids(plain_source_tree))
    if frid not in frids:
        raise ValueError(f"Functionality `{frid}` does not exist.")
    return frids, frids.index(frid)


def get_next_frid(plain_source_tree: dict, frid: str) -> str | None:
    frids, index = _position(plain_source_tree, frid)
    return frids[index + 1] if index + 1 < len(frids) else None


def get_previous_frid(plain_source_tree: dict, frid: str) -> str | None:
    frids, index = _position(plain_source_tree, frid)
    return frids[index - 1] if index > 0 else None


def get_frids_before(plain_source_tree: dict, target_frid: str) -> list[str]:
    """The func-ids that come before the given one."""
    before = []
    for frid in get_frids(plain_source_tree):
        if frid == target_frid:
            break
        before.append(frid)
    return before


def get_frids_range(plain_source: dict, start: str, end: str | None = None) -> list[str]:
    """The func-ids from start through end, both included. Without an end, through the last one."""
    frids = list(get_frids(plain_source))
    for name, frid in (("start", start), ("end", end)):
        if frid is not None and frid not in frids:
            raise InvalidFridArgument(f"Invalid {name} functionality: `{frid}` does not exist.")
    first = frids.index(start)
    last = frids.index(end) if end is not None else len(frids) - 1
    if first > last:
        raise InvalidFridArgument(f"Invalid range: the start `{start}` comes after the end `{end}`.")
    return frids[first : last + 1]


def has_acceptance_tests(plain_source_tree: dict) -> bool:
    """True when at least one functionality of the tree has an acceptance scenario."""
    return any(
        functionality.get(ACCEPTANCE_TESTS) for functionality in plain_source_tree.get(FUNCTIONAL_REQUIREMENTS) or []
    )


def get_specifications_for_frid(
    plain_source_tree: dict, frid: str, replace_code_variables: bool = True
) -> tuple[dict, dict | None]:
    """The texts that specify one functionality, and the code variables of these texts."""
    _, index = _position(plain_source_tree, frid)
    functionalities = plain_source_tree[FUNCTIONAL_REQUIREMENTS][: index + 1]
    entries = [entry for section in LIST_SECTIONS for entry in plain_source_tree.get(section) or []]
    code_variables: dict = {}
    for entry in [*entries, *functionalities]:
        for variable in entry.get("code_variables") or []:
            name, value = variable["name"], variable["value"]
            if code_variables.setdefault(name, value) != value:
                raise ValueError(
                    f"Code variable `{name}` has two values in the specifications of functionality `{frid}`: "
                    f"`{code_variables[name]}` and `{value}`."
                )

    def text(markdown: str) -> str:
        if not replace_code_variables or not code_variables:
            return markdown
        return _PLACEHOLDER_PATTERN.sub(lambda match: str(code_variables.get(match.group(1), match.group(0))), markdown)

    specifications: dict = {
        section: [text(entry["markdown"]) for entry in plain_source_tree.get(section) or []]
        for section in LIST_SECTIONS
    }
    specifications[FUNCTIONAL_REQUIREMENTS] = [text(functionality["markdown"]) for functionality in functionalities]
    for key in (CONFORMANCE_TESTS, ACCEPTANCE_TESTS):
        specifications[key] = [
            {"id": scenario["id"], "text": text(scenario["text"])} for scenario in functionalities[-1].get(key) or []
        ]
    return specifications, code_variables or None


def collect_linked_resources(
    plain_source_tree: dict,
    linked_resources_list: list,
    specifications_list: list[str] | None,
    include_test_scenarios: bool,
    frid: str | None = None,
) -> bool:
    """Add the linked resources of a tree to the list and order the list by text.

    With a func-id, the functionalities are read through the given one; the result is True when it was reached.
    """

    def add(resource: dict, section: str) -> None:
        for known in linked_resources_list:
            same_text, same_target = known["text"] == resource["text"], known["target"] == resource["target"]
            if same_text and same_target:
                if section not in known["sections"]:
                    known["sections"].append(section)
                return
            if same_text:
                raise ValueError(
                    f"The link text `{resource['text']}` is used for two targets: "
                    f"`{known['target']}` and `{resource['target']}`."
                )
            if same_target:
                raise ValueError(
                    f"The linked file `{resource['target']}` has two link texts: "
                    f"`{known['text']}` and `{resource['text']}`."
                )
        linked_resources_list.append({"text": resource["text"], "target": resource["target"], "sections": [section]})

    if frid is not None:
        _position(plain_source_tree, frid)
    reached = False
    for section in SECTIONS:
        if specifications_list is not None and section not in specifications_list:
            continue
        for entry in plain_source_tree.get(section) or []:
            for resource in entry.get("linked_resources") or []:
                add(resource, section)
            if section != FUNCTIONAL_REQUIREMENTS:
                continue
            if include_test_scenarios and frid in (None, entry["id"]):
                for key in (CONFORMANCE_TESTS, ACCEPTANCE_TESTS):
                    for scenario in entry.get(key) or []:
                        for resource in scenario.get("linked_resources") or []:
                            add(resource, section)
            if entry["id"] == frid:
                reached = True
                break
    linked_resources_list.sort(key=lambda resource: resource["text"])
    return reached


def hash_text(text: str) -> str:
    """The SHA-256 hash of the UTF-8 bytes of a text, as lowercase hexadecimal characters."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def get_hash_value(specifications) -> str:
    """The hash of the JSON text of a value."""
    return hash_text(json.dumps(specifications, indent=4))
