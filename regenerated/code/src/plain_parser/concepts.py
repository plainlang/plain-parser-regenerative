"""Concept questions of a tree."""

from __future__ import annotations

from typing import Any

from plain_parser._concept_tokens import PREDEFINED_CONCEPTS, defined_names, tokens_of, with_values

__all__ = ["undefined_concepts"]


def undefined_concepts(text: str, tree: dict[str, Any]) -> list[str]:
    """Each concept token of the text that the `definitions` of the tree do not define and that is not predefined, once."""
    defined: set[str] = set()
    for entry in tree.get("definitions") or []:
        defined.update(defined_names(with_values(entry)))
    undefined: list[str] = []
    for token in tokens_of(text):
        if token not in defined and token not in PREDEFINED_CONCEPTS and token not in undefined:
            undefined.append(token)
    return undefined
