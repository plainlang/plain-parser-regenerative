"""Concept tokens in a text: where they are, which are predefined, which a definitions item defines."""

from __future__ import annotations

import re
from typing import Any, Iterator

CONCEPT_TOKEN = re.compile(r"(?<![A-Za-z0-9]):[+\-.0-9A-Za-z_]+:")
PREDEFINED_CONCEPTS = frozenset(
    (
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
    )
)
DEFINITION = re.compile(r"- :[^:]+:(?:,\s*:[^:]+:)*")
DEFINED_NAME = re.compile(r":[^:]+:")


def tokens_of(text: str) -> Iterator[str]:
    """Each concept token of a text, in reading order, code spans included."""
    for found in CONCEPT_TOKEN.finditer(text):
        yield found.group()


def with_values(entry: dict[str, Any], key: str = "markdown") -> str:
    """The text of an entry with the `{{ name }}` of each code variable it records written as its value."""
    text = entry.get(key, "")
    for variable in entry.get("code_variables") or []:
        text = text.replace("{{ " + variable["name"] + " }}", str(variable["value"]))
    return text


def defined_names(text: str) -> list[str]:
    """The names, with their colons, of the first definition in a text; none when it holds no definition."""
    found = DEFINITION.search(text)
    return DEFINED_NAME.findall(found.group()) if found else []
