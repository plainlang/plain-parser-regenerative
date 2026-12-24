"""Fenced code blocks: inside one, every line is text."""

import re

_FENCE_PATTERN = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")


class FenceTracker:
    """Follows the lines of a text and tells which of them belong to a fenced code block."""

    def __init__(self) -> None:
        self.fence: str | None = None

    @property
    def is_open(self) -> bool:
        return self.fence is not None

    def feed(self, line: str) -> bool:
        """True when the line is a fence line or a line inside a fenced code block."""
        match = _FENCE_PATTERN.match(line)
        if self.fence is not None:
            if match and match.group(1)[0] == self.fence[0] and len(match.group(1)) >= len(self.fence):
                if not match.group(2).strip():
                    self.fence = None
            return True
        if match and not (match.group(1)[0] == "`" and "`" in match.group(2)):
            self.fence = match.group(1)
            return True
        return False
