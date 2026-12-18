"""The placeholders of code variables in a rendered text: read as values, or written as `{{ name }}`."""

from __future__ import annotations

import re
from typing import Any, Sequence


class Placeholders:
    """The code variables a render recorded, and what a text that holds their placeholders reads as."""

    def __init__(self, records: Sequence[dict[str, Any]]) -> None:
        self.records = list(records)
        self._by_placeholder = {record["placeholder"]: record for record in self.records}
        self._order = {record["placeholder"]: index for index, record in enumerate(self.records)}
        self._pattern = (
            re.compile("|".join(re.escape(found) for found in self._by_placeholder)) if self.records else None
        )

    def as_values(self, text: str) -> str:
        """The text with each placeholder written as the value of its code variable."""
        if self._pattern is None:
            return text
        return self._pattern.sub(lambda found: str(self._by_placeholder[found.group()]["value"]), text)

    def as_names(self, text: str) -> str:
        """The text with each placeholder written `{{ <name> }}`."""
        if self._pattern is None:
            return text
        return self._pattern.sub(lambda found: "{{ " + self._by_placeholder[found.group()]["name"] + " }}", text)

    def held_by(self, text: str) -> list[dict[str, Any]]:
        """The name and value of each code variable whose placeholder the text holds, in the order rendered."""
        if self._pattern is None:
            return []
        found = {match.group() for match in self._pattern.finditer(text)}
        ordered = sorted(found, key=self._order.__getitem__)
        return [
            {"name": self._by_placeholder[each]["name"], "value": self._by_placeholder[each]["value"]}
            for each in ordered
        ]
