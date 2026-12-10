"""The Liquid of a plain file: its environment, tags and filters, and the render with the file line of each rendered line."""

from __future__ import annotations

import bisect
import io
import re
import secrets
from dataclasses import dataclass, field
from typing import Any, Sequence, TextIO

from liquid2 import (
    Environment,
    FalsyStrictUndefined,
    FileSystemLoader,
    Node,
    RenderContext,
    TemplateSource,
    TokenStream,
)
from liquid2.builtin import (
    Content,
    EchoTag,
    FilteredExpression,
    IncludeTag,
    Output,
    Path,
    PositionalArgument,
    RawTag,
    StringLiteral,
)
from liquid2.exceptions import (
    LiquidError,
    LiquidSyntaxError,
    LiquidTypeError,
    TemplateNotFoundError,
    UndefinedError,
)
from liquid2.filter import with_context
from liquid2.stringify import to_liquid_string
from liquid2.token import CommentToken, ContentToken, LinesToken, OutputToken, RawToken, TagToken

_NODE_OF = {tag.__name__: tag.node_class for tag in (Content, Output, RawTag, EchoTag, IncludeTag)}
ContentNode = _NODE_OF["Content"]
OutputNode = _NODE_OF["Output"]
RawNode = _NODE_OF["RawTag"]
EchoNode = _NODE_OF["EchoTag"]
IncludeNode = _NODE_OF["IncludeTag"]

_MARKUP_TOKENS = (ContentToken, RawToken, CommentToken, OutputToken, TagToken, LinesToken)
_RESERVED_NAMES = frozenset(
    ("and", "blank", "contains", "empty", "false", "if", "nil", "not", "null", "or", "true", "with")
)
_LIQUID_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*")
_RAW_OPEN = re.compile(r"\{%[-~+]?\s*raw\s*[-~+]?%\}")
_SEGMENT = re.compile(r"[^\n]*\n|[^\n]+")
_LEADING_SPACES = re.compile(r" *")
_PLACEHOLDER_ATTEMPTS = 5


class TemplateNotUtf8(LiquidError):
    """An included template whose bytes are not UTF-8."""

    def __init__(self, decode_error: str, *, template: str) -> None:
        super().__init__(decode_error, token=None, template_name=template)
        self.template = template


class ProhibitedCharacterError(LiquidTypeError):
    """A value that holds a character its `prohibited_chars` filter forbids."""

    def __init__(self, character: str, value: str) -> None:
        super().__init__(f"prohibited character {character!r}", token=None)
        self.character = character
        self.value = value


class SourceInfo:
    """The lines of a template's source, and where each of its markup tokens really starts."""

    def __init__(self, env: Environment, source: str) -> None:
        self.line_starts = [0]
        position = source.find("\n")
        while position != -1:
            self.line_starts.append(position + 1)
            position = source.find("\n", position + 1)
        # The start liquid2 gives the markup after a comment is stale, its stop is right, and markup is contiguous.
        self.starts: dict[int, int] = {}
        try:
            previous = 0
            for markup in env.tokenize(source):
                self.starts[markup.stop] = previous
                previous = markup.stop
        except LiquidError:
            self.starts = {}

    def line(self, offset: int) -> int:
        return bisect.bisect_right(self.line_starts, offset)

    def column(self, offset: int) -> int:
        return offset - self.line_starts[self.line(offset) - 1]

    def start_of(self, token: Any) -> int:
        if isinstance(token, _MARKUP_TOKENS):
            return self.starts.get(token.stop, token.start)
        return token.start


class RenderState:
    """Everything one read of one file collects while its Liquid renders."""

    def __init__(self, template_dirs: Sequence[str]) -> None:
        self.template_dirs = [str(directory) for directory in template_dirs]
        self.included: dict[str, str] = {}
        self.records: list[dict[str, Any]] = []
        self.pending_name: str | None = None
        self.prefix = secrets.token_hex(8)
        self.line_hint = 1
        self._counter = 0
        self._infos: dict[str, SourceInfo] = {}
        self.env: Environment | None = None

    def info(self, source: str) -> SourceInfo:
        found = self._infos.get(source)
        if found is None:
            assert self.env is not None
            found = self._infos[source] = SourceInfo(self.env, source)
        return found

    def line_of(self, token: Any) -> int:
        info = self.info(token.source)
        self.line_hint = info.line(info.start_of(token))
        return self.line_hint

    def new_placeholder(self) -> str:
        self._counter += 1
        return f"{self.prefix}{self._counter:06d}"


class LineBuffer(io.StringIO):
    """An output buffer that notes the file line each rendered line starts from."""

    def __init__(self) -> None:
        super().__init__()
        self.origins: list[int] = []
        self._open = False
        self.last_line = 1

    def put(self, text: str, line: int, *, follow: bool = False) -> int:
        """Write text from `line` of the file; with `follow` each line break moves the file line on."""
        for found in _SEGMENT.finditer(text):
            segment = found.group()
            if not self._open:
                self.origins.append(line)
                self._open = True
            super().write(segment)
            self.last_line = line
            if segment.endswith("\n"):
                self._open = False
                if follow:
                    line += 1
        return len(text)

    def write(self, text: str) -> int:  # type: ignore[override]
        return self.put(text, self.last_line)

    def line_origins(self, text: str) -> list[int]:
        """The file line of each line of the rendered text, one entry per line."""
        origins = list(self.origins)
        while len(origins) < text.count("\n") + 1:
            origins.append(self.last_line)
        return origins


def emit(buffer: TextIO, text: str, line: int, *, follow: bool = False) -> int:
    if isinstance(buffer, LineBuffer):
        return buffer.put(text, line, follow=follow)
    return buffer.write(text)


class PlainLoader(FileSystemLoader):
    """Finds an included template in the template directories, in order, and records its text."""

    def __init__(self, state: RenderState) -> None:
        super().__init__(state.template_dirs)
        self.state = state

    def get_source(self, env: Environment, template_name: str, *, context: Any = None, **kwargs: object) -> TemplateSource:
        path = self.resolve_path(template_name)
        try:
            text = path.read_bytes().decode("utf-8")
        except UnicodeDecodeError as error:
            raise TemplateNotUtf8(str(error), template=str(path)) from error
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        self.state.included[template_name] = text
        return TemplateSource(text.rstrip(), str(path), None)


def code_variable_name(expression: Any) -> str | None:
    """The name a CodeVariable output reads, or None for any other output."""
    if type(expression) is not FilteredExpression or not expression.filters:
        return None
    if [f.name for f in expression.filters] not in (["code_variable"], ["prohibited_chars", "code_variable"]):
        return None
    left = expression.left
    if not isinstance(left, Path) or len(left.path) != 1:
        return None
    name = left.path[0]
    if not isinstance(name, str) or not _LIQUID_NAME.fullmatch(name) or name in _RESERVED_NAMES:
        return None
    return name


class PlainContentNode(ContentNode):
    def render_to_output(self, context: RenderContext, buffer: TextIO) -> int:
        text = context.env.trim(self.text, self.left_trim, self.right_trim)
        if not text:
            return 0
        info = context.env.state.info(self.token.source)
        start = self.token.stop - len(self.text) + self.text.find(text)
        return emit(buffer, text, info.line(start), follow=True)


class PlainContent(Content):
    node_class = PlainContentNode


class PlainRawNode(RawNode):
    def render_to_output(self, context: RenderContext, buffer: TextIO) -> int:
        if not self.text:
            return 0
        source = self.token.source
        info = context.env.state.info(source)
        start = info.start_of(self.token)
        opened = _RAW_OPEN.match(source, start)
        begin = opened.end() if opened else start
        found = source.find(self.text, begin)
        return emit(buffer, self.text, info.line(found if found >= 0 else begin), follow=True)


class PlainRawTag(RawTag):
    node_class = PlainRawNode


class PlainOutputNode(OutputNode):
    def __init__(self, token: Any, expression: Any) -> None:
        super().__init__(token, expression)
        self.code_name = code_variable_name(expression)

    def render_to_output(self, context: RenderContext, buffer: TextIO) -> int:
        state = context.env.state
        line = state.line_of(self.token)
        state.pending_name = self.code_name
        try:
            value = self.expression.evaluate(context)
        finally:
            state.pending_name = None
        return emit(buffer, to_liquid_string(value, auto_escape=context.auto_escape), line)


class PlainOutput(Output):
    node_class = PlainOutputNode


class PlainEchoNode(EchoNode):
    def render_to_output(self, context: RenderContext, buffer: TextIO) -> int:
        line = context.env.state.line_of(self.token)
        value = self.expression.evaluate(context)
        return emit(buffer, to_liquid_string(value, auto_escape=context.auto_escape), line)


class PlainEchoTag(EchoTag):
    node_class = PlainEchoNode


def _on_comment_line(state: RenderState, token: Any) -> bool:
    """Whether the first non-blank character of the line the tag starts on is `>`."""
    source = token.source
    start = state.info(source).start_of(token)
    begin = source.rfind("\n", 0, start) + 1
    end = source.find("\n", start)
    return source[begin : len(source) if end < 0 else end].lstrip().startswith(">")


class LiteralIncludeNode(Node):
    """An include tag on a comment line, written as it stands."""

    __slots__ = ()

    def __init__(self, token: Any) -> None:
        super().__init__(token)
        self.blank = False

    def render_to_output(self, context: RenderContext, buffer: TextIO) -> int:
        source = self.token.source
        info = context.env.state.info(source)
        start = info.start_of(self.token)
        return emit(buffer, source[start : self.token.stop], info.line(start), follow=True)


class PlainIncludeNode(IncludeNode):
    def render_to_output(self, context: RenderContext, buffer: TextIO) -> int:
        env = context.env
        line = env.state.line_of(self.token)
        try:
            text = self._render_template(context)
        except LiquidError as error:
            error.include_line = line  # type: ignore[attr-defined]
            raise
        source = self.token.source
        info = env.state.info(source)
        start = info.start_of(self.token)
        indent = _LEADING_SPACES.match(source, source.rfind("\n", 0, start) + 1).group()
        lines = text.split("\n")
        indented = [lines[0]] + [indent + each if each.strip() else each for each in lines[1:]]
        return emit(buffer, "\n".join(indented), line)

    def _render_template(self, context: RenderContext) -> str:
        name = self.name.evaluate(context)
        try:
            template = context.env.get_template(str(name), context=context, tag=self.tag)
        except TemplateNotFoundError as error:
            error.token = self.name.token
            error.template_name = context.template.full_name()
            raise
        except LiquidError as error:
            error.in_parse = True  # type: ignore[attr-defined]
            raise
        namespace = dict(arg.evaluate(context) for arg in self.args)
        inner = io.StringIO()
        with context.extend(namespace, template=template):
            if self.var:
                value = self.var.evaluate(context)
                key = self.alias or template.name.split(".")[0]
                if isinstance(value, Sequence) and not isinstance(value, str):
                    for item in value:
                        namespace[key] = item
                        template.render_with_context(context, inner, partial=True)
                else:
                    namespace[key] = value
                    template.render_with_context(context, inner, partial=True)
            else:
                template.render_with_context(context, inner, partial=True)
        return inner.getvalue()


class PlainIncludeTag(IncludeTag):
    node_class = PlainIncludeNode

    def parse(self, stream: TokenStream) -> Node:
        token = stream.current()
        if _on_comment_line(self.env.state, token):
            return LiteralIncludeNode(token)
        return super().parse(stream)


@with_context
def code_variable(value: object, *, context: RenderContext) -> object:
    """A CodeVariable output gives a placeholder and records the variable; any other use gives its input back."""
    state = context.env.state
    name, state.pending_name = state.pending_name, None
    if name is None:
        return value
    placeholder = state.new_placeholder()
    state.records.append(
        {"placeholder": placeholder, "name": name, "value": to_liquid_string(value, auto_escape=False)}
    )
    return placeholder


def _validate_code_variable(env: Environment, token: Any, name: str, args: list[Any]) -> None:
    if args:
        raise LiquidSyntaxError(f"{name} takes no arguments", token=token)


code_variable.validate = _validate_code_variable  # type: ignore[attr-defined]


def prohibited_chars(value: object, characters: str) -> object:
    """The input, unless as Liquid prints it, it holds a character of the argument."""
    printed = to_liquid_string(value, auto_escape=False)
    for character in characters:
        if character in printed:
            raise ProhibitedCharacterError(character, printed)
    return value


def _validate_prohibited_chars(env: Environment, token: Any, name: str, args: list[Any]) -> None:
    if len(args) != 1 or not isinstance(args[0], PositionalArgument) or not isinstance(args[0].value, StringLiteral):
        raise LiquidSyntaxError(f"{name} takes one string written in the tag", token=token)


prohibited_chars.validate = _validate_prohibited_chars  # type: ignore[attr-defined]


class PlainEnvironment(Environment):
    """The Liquid environment of one read: strict about undefined variables, with the include and filters of plain."""

    def __init__(self, state: RenderState) -> None:
        self.state = state
        state.env = self
        super().__init__(loader=PlainLoader(state), undefined=FalsyStrictUndefined)

    def setup_tags_and_filters(self) -> None:
        super().setup_tags_and_filters()
        self.filters["code_variable"] = code_variable
        self.filters["prohibited_chars"] = prohibited_chars
        self.tags["__CONTENT"] = PlainContent(self)
        self.tags["__RAW"] = PlainRawTag(self)
        self.tags["__OUTPUT"] = PlainOutput(self)
        self.tags["echo"] = PlainEchoTag(self)
        self.tags["include"] = PlainIncludeTag(self)


@dataclass
class LiquidFault:
    """The error of a Liquid render: which error, its fields and the file line it is about."""

    name: str
    fields: dict[str, Any]
    line: int | None


@dataclass
class LiquidRender:
    text: str | None
    origins: list[int] | None
    included: dict[str, str]
    code_variables: list[dict[str, Any]]
    fault: LiquidFault | None = None
    state: RenderState | None = field(default=None, repr=False)


def describe(error: LiquidError, state: RenderState, *, parsing: bool) -> LiquidFault:
    """The fault a Liquid error stands for; `parsing` says the module's own body failed to parse."""
    token = error.token
    position: tuple[int, int] | None = None
    if token is not None and token.start >= 0:
        info = state.info(token.source)
        start = info.start_of(token)
        position = (info.line(start), info.column(start))
    include_line = getattr(error, "include_line", None)
    where: dict[str, Any] = {}
    if error.template_name:
        where["template"] = error.template_name
    if position is not None:
        where["line"], where["column"] = position
    message = str(error.message)

    if isinstance(error, TemplateNotUtf8):
        return LiquidFault("template-not-utf8", {"template": error.template, "decode_error": message}, include_line)
    if isinstance(error, UndefinedError):
        name, fields = "undefined-liquid-variable", {"template": error.template_name or "", "engine_message": message}
    elif isinstance(error, TemplateNotFoundError):
        name, fields = "included-template-not-found", {"template": message, "engine_message": message}
    elif isinstance(error, ProhibitedCharacterError):
        name, fields = "prohibited-character-in-value", {"character": error.character, "value": error.value}
    elif parsing or getattr(error, "in_parse", False):
        name, fields = "invalid-liquid", {**where, "engine_message": message}
    else:
        name, fields = "liquid-render-error", {**where, "engine_message": message}

    if include_line is not None:
        line: int | None = include_line
    elif position is not None:
        line = position[0]
    elif name == "invalid-liquid":
        line = None
    else:
        line = state.line_hint
    return LiquidFault(name, fields, line)


def render_liquid(body: str, template_dirs: Sequence[str], template_name: str) -> LiquidRender:
    """Render the Liquid template `body`, its `include` tags looking in `template_dirs`."""
    for _ in range(_PLACEHOLDER_ATTEMPTS):
        state = RenderState(template_dirs)
        env = PlainEnvironment(state)
        try:
            template = env.from_string(body, name=template_name)
        except LiquidError as error:
            return LiquidRender(None, None, state.included, [], describe(error, state, parsing=True), state)
        buffer = LineBuffer()
        context = RenderContext(template, global_data=template.make_globals({}))
        try:
            template.render_with_context(context, buffer)
        except LiquidError as error:
            return LiquidRender(None, None, state.included, [], describe(error, state, parsing=False), state)
        if any(state.prefix in source for source in (body, *state.included.values())):
            continue
        text = buffer.getvalue()
        records = [record for record in state.records if record["placeholder"] in text]
        return LiquidRender(text, buffer.line_origins(text), state.included, records, None, state)
    raise RuntimeError("no placeholder prefix that no text holds")
