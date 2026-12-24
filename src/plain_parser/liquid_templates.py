"""Liquid: variables, conditions, loops, the include tag, and the filters for code variables."""

import io
import re

from liquid2 import Environment, StrictUndefined, TemplateSource
from liquid2.builtin import IncludeTag
from liquid2.builtin.tags.include_tag import IncludeNode
from liquid2.exceptions import LiquidError, TemplateNotFoundError
from liquid2.loader import BaseLoader

from plain_parser.exceptions import InvalidLiquidVariableName, PlainSyntaxError
from plain_parser.fences import FenceTracker
from plain_parser.loaders import resolve_linked_resource

_OUTPUT_PATTERN = re.compile(r"\{\{-?\s*([A-Za-z_][A-Za-z0-9_]*)[^{}]*?\}\}")
_CODE_VARIABLE_FILTER_PATTERN = re.compile(r"\|\s*code_variable\b(?!\s*:)")
_RAW_BLOCK_PATTERN = re.compile(r"(\{%-?\s*raw\s*-?%\}.*?\{%-?\s*endraw\s*-?%\})", re.DOTALL)
_MARKER_PATTERN = re.compile("\x02(\\d+)\x03")


class TemplateDoesNotExistError(Exception):
    """An included template file is in none of the search directories."""


class CodeVariables:
    """The code variables that one text keeps as placeholders."""

    def __init__(self) -> None:
        self.values: list[tuple[str, str]] = []

    def restore(self, text: str) -> tuple[str, list[dict]]:
        """Put `{{ name }}` in place of each marker. Returns the text and the code variables it holds."""
        found: list[dict] = []

        def placeholder(match: re.Match) -> str:
            name, value = self.values[int(match.group(1))]
            entry = {"name": name, "value": value}
            if entry not in found:
                found.append(entry)
            return "{{ " + name + " }}"

        return _MARKER_PATTERN.sub(placeholder, text), found


class _Marker(str):
    """The marker of a code variable in the output. It keeps the value for later filters."""

    value: str = ""


def is_comment(line: str) -> bool:
    return line.lstrip().startswith(">")


def _prepare_source(source: str) -> str:
    """Make comment lines outside code blocks empty comments, and give the code_variable filter the name of its variable."""
    fences = FenceTracker()
    lines = [line if fences.feed(line) or not is_comment(line) else ">" for line in source.split("\n")]

    def name_code_variable(match: re.Match) -> str:
        return _CODE_VARIABLE_FILTER_PATTERN.sub(f'| code_variable: "{match.group(1)}"', match.group(0))

    # The text of a raw block stays as written.
    parts = _RAW_BLOCK_PATTERN.split("\n".join(lines))
    return "".join(part if index % 2 else _OUTPUT_PATTERN.sub(name_code_variable, part) for index, part in enumerate(parts))


class _SearchDirsLoader(BaseLoader):
    def __init__(self, dirs: list[str]) -> None:
        self.dirs = dirs
        self.missing: str | None = None

    def get_source(self, env, template_name, *, context=None, **kwargs):
        path = resolve_linked_resource(self.dirs, template_name)
        if path is None:
            self.missing = template_name
            raise TemplateNotFoundError(template_name)
        with open(path, encoding="utf-8") as f:
            source = f.read().replace("\r\n", "\n")
        return TemplateSource(_prepare_source(source), template_name, None)


class _IndentedIncludeNode(IncludeNode):
    """Include a template. Each line after the first gets the indentation of the tag."""

    def render_to_output(self, context, buffer) -> int:
        included = io.StringIO()
        super().render_to_output(context, included)
        lines = included.getvalue().rstrip("\n").split("\n")
        source = getattr(self.token, "source", "")
        line_start = source.rfind("\n", 0, self.token.start) + 1
        line = source[line_start : self.token.start]
        indent = line[: len(line) - len(line.lstrip())]
        text = "\n".join([lines[0], *(indent + rest if rest else rest for rest in lines[1:])])
        buffer.write(text)
        return len(text)


class _IndentedIncludeTag(IncludeTag):
    node_class = _IndentedIncludeNode


def _error_text(error: Exception) -> str:
    try:
        return str(error)
    except Exception:
        return getattr(error, "message", None) or type(error).__name__


def render(text: str, template_dirs: list[str], place: str) -> tuple[str, CodeVariables]:
    """Render a text with Liquid. Returns the text and the code variables it keeps as markers."""
    code_variables = CodeVariables()

    def code_variable(left: object, name: str = "") -> str:
        value = str(getattr(left, "value", left))
        marker = _Marker(f"\x02{len(code_variables.values)}\x03")
        marker.value = value
        code_variables.values.append((name, value))
        return marker

    def prohibited_chars(left: object, chars: str = "") -> object:
        value = str(getattr(left, "value", left))
        found = [char for char in str(chars) if char in value]
        if found:
            raise InvalidLiquidVariableName(
                f"Invalid Liquid variable value '{value}' in {place}: it holds the prohibited "
                f"character(s) {' '.join(repr(char) for char in found)}."
            )
        return left

    loader = _SearchDirsLoader(template_dirs)
    environment = Environment(loader=loader, undefined=StrictUndefined)
    environment.tags["include"] = _IndentedIncludeTag(environment)
    environment.filters["code_variable"] = code_variable
    environment.filters["prohibited_chars"] = prohibited_chars
    try:
        rendered = environment.from_string(_prepare_source(text)).render()
    except TemplateNotFoundError:
        raise TemplateDoesNotExistError(
            f"Template file '{loader.missing}' that {place} includes was not found in: {', '.join(template_dirs)}."
        ) from None
    except LiquidError as error:
        raise PlainSyntaxError(f"Plain syntax error: Liquid error in {place}: {_error_text(error)}") from None
    return rendered, code_variables
