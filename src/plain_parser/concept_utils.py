"""Concept definitions: which concepts a module defines and uses, and the order of the definitions."""

import re

from plain_parser import plain_spec
from plain_parser.exceptions import PlainSyntaxError

CONCEPT_NAME = r"[+\-.0-9A-Za-z_]+"
CONCEPT_PATTERN = re.compile(rf":{CONCEPT_NAME}:")
DEFINITION_START_PATTERN = re.compile(rf"^- (:{CONCEPT_NAME}:(?:\s*,\s*:{CONCEPT_NAME}:)*)")

DEFAULT_CONCEPTS = {
    ":ConformanceTests:",
    ":UnitTests:",
    ":AcceptanceTest:",
    ":AcceptanceTests:",
    ":Implementation:",
    ":plainDefinitions:",
    ":plainImplementationReqs:",
    ":plainFunctionality:",
    ":plainTestReqs:",
    ":plainImplementationCode:",
}


def find_concepts(text: str) -> list[str]:
    """The concept tokens of a text, each once, in the order of their first use."""
    return list(dict.fromkeys(CONCEPT_PATTERN.findall(text)))


def defined_concepts(definition_markdown: str) -> list[str]:
    """The concept tokens that a definition item defines. Empty when the item does not start with a token."""
    match = DEFINITION_START_PATTERN.match(definition_markdown)
    return CONCEPT_PATTERN.findall(match.group(1)) if match else []


def collect_concepts(tree: dict) -> tuple[list[str], list[str]]:
    """The concept tokens a tree defines, and the errors of its definitions."""
    concepts: list[str] = []
    errors = []
    duplicates = []
    for definition in tree.get(plain_spec.DEFINITIONS) or []:
        markdown = definition["markdown"]
        defined = defined_concepts(markdown)
        if not defined:
            first_line = markdown.split("\n")[0]
            errors.append(
                f"Invalid definition: {first_line} A definition starts with `- :<concept>:`, and a concept name "
                "holds only letters, digits, `+`, `-`, `.` and `_`."
            )
        for concept in defined:
            if (concept in concepts or concept in DEFAULT_CONCEPTS) and concept not in duplicates:
                duplicates.append(concept)
            concepts.append(concept)
    if duplicates:
        errors.append(f"Concepts were defined more than once: {', '.join(duplicates)}.")
    return list(dict.fromkeys(concepts)), errors


def find_undefined_concepts(tree: dict, known: set[str]) -> list[str]:
    """One error for each concept token that the tree uses and that is not known."""
    errors = []
    reported = set()
    for section in plain_spec.SECTIONS:
        for item in tree.get(section) or []:
            for concept in find_concepts(item["markdown"]):
                if concept not in known and concept not in reported:
                    reported.add(concept)
                    first_line = item["markdown"].split("\n")[0]
                    errors.append(f"Concept {concept} is not defined in the definitions. {section}: {first_line}")
    return errors


def sort_definitions(definitions: list[dict]) -> list[dict]:
    """The definitions in an order where each one comes after the definitions of the concepts it uses."""
    owner = {}
    for index, definition in enumerate(definitions):
        for concept in defined_concepts(definition["markdown"]):
            owner.setdefault(concept, index)
    needs = []
    for index, definition in enumerate(definitions):
        used = {owner[concept] for concept in find_concepts(definition["markdown"]) if concept in owner}
        needs.append(used - {index})
    ordered: list[int] = []
    placed: set[int] = set()
    while len(ordered) < len(definitions):
        ready = next((i for i in range(len(definitions)) if i not in placed and needs[i] <= placed), None)
        if ready is None:
            raise PlainSyntaxError(_cycle_message(definitions, needs, placed))
        ordered.append(ready)
        placed.add(ready)
    return [definitions[index] for index in ordered]


def _cycle_message(definitions: list[dict], needs: list[set[int]], placed: set[int]) -> str:
    start = next(i for i in range(len(definitions)) if i not in placed)
    path = [start]
    while True:
        following = min(index for index in needs[path[-1]] if index not in placed)
        if following in path:
            cycle = path[path.index(following) :]
            break
        path.append(following)
    names = [defined_concepts(definitions[index]["markdown"])[0] for index in cycle]
    lines = [definitions[index]["markdown"].split("\n")[0] for index in cycle]
    return (
        "Plain syntax error: Found a cycle in the concept definitions. Cycles are not allowed.\n"
        f"Cycle: {' -> '.join([*names, names[0]])}\n" + "\n".join(lines)
    )


def validate_concepts(tree: dict, place: str) -> None:
    """Check the definitions and the concept use of a tree, and put its definitions in order."""
    concepts, errors = collect_concepts(tree)
    errors.extend(find_undefined_concepts(tree, set(concepts) | DEFAULT_CONCEPTS))
    if errors:
        raise PlainSyntaxError(
            f"Plain syntax error: Found {len(errors)} error(s) in {place}:\n" + "\n".join(errors)
        )
    if tree.get(plain_spec.DEFINITIONS):
        tree[plain_spec.DEFINITIONS] = sort_definitions(tree[plain_spec.DEFINITIONS])
