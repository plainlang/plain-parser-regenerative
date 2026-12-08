"""Liquid environment and rendering of a module's body."""

from __future__ import annotations

from typing import Any, TextIO

from liquid2 import Environment, FalsyStrictUndefined
from liquid2.builtin import FileSystemLoader
from liquid2.builtin.content import Content, ContentNode
from liquid2.builtin.tags.raw_tag import RawNode, RawTag
from liquid2.builtin.output import Output, OutputNode
from liquid2.stringify import to_liquid_string
from liquid2.builtin.tags.include_tag import IncludeNode, IncludeTag
from liquid2.exceptions import (
    LiquidError,
    LiquidSyntaxError,
    TemplateNotFoundError,
    UndefinedError,
)


class TemplateNotUtf8(Exception):
    def __init__(self, template: str, decode_error: str):
        super().__init__(decode_error)
        self.template = template
        self.decode_error = decode_error


class _Loader(FileSystemLoader):
    def __init__(self, dirs: list[str], record: dict[str, str]):
        super().__init__(dirs)
        self.record = record

    def get_source(self, env, template_name, **kwargs):
        path = self.resolve_path(template_name)
        try:
            source, mtime = self._read(path)
        except UnicodeDecodeError as error:
            raise TemplateNotUtf8(str(path), str(error)) from error
        self.record[template_name] = source
        return super_source(self, path, source.rstrip(), mtime)


def super_source(loader, path, source, mtime):
    from functools import partial

    from liquid2.loader import TemplateSource

    return TemplateSource(source, str(path), partial(loader._uptodate, path, mtime))


def position(error: LiquidError) -> tuple[int | None, int | None]:
    token = error.token
    if token is None or token.start < 0:
        return None, None
    before = token.source[: token.start]
    return before.count("\n") + 1, token.start - (before.rfind("\n") + 1)


class _IncludeNode(IncludeNode):
    def render_to_output(self, context, buffer: TextIO) -> int:
        token = self.token
        source = token.source
        line_start = source.rfind("\n", 0, token.start) + 1
        line_end = source.find("\n", token.start)
        line_text = source[line_start : line_end if line_end >= 0 else len(source)]
        if line_text.lstrip().startswith(">"):
            text = source[token.start : token.stop]
            context.env.cv_state.note(buffer, text, _line_of(token), True)
            buffer.write(text)
            return len(text)
        indent = line_text[: len(line_text) - len(line_text.lstrip(" "))]
        out = _Buffer()
        try:
            try:
                context.env.get_template(
                    str(self.name.evaluate(context)), context=context, tag=self.tag
                )
            except TemplateNotFoundError:
                pass  # the parent raises it with the right token
            except LiquidError as error:
                error.parse_phase = True  # type: ignore[attr-defined]
                raise
            super().render_to_output(context, out)  # type: ignore[arg-type]
        except (LiquidError, TemplateNotUtf8, ProhibitedChar) as error:
            error.include_line = _line_of(token)  # type: ignore[attr-defined]
            raise
        text = out.getvalue()
        if indent:
            parts = text.split("\n")
            text = "\n".join(
                [parts[0]] + [indent + p if p.strip() else p for p in parts[1:]]
            )
        context.env.cv_state.note(buffer, text, _line_of(token), False)
        buffer.write(text)
        return len(text)


class _ContentNode(ContentNode):
    def render_to_output(self, context, buffer) -> int:
        text = context.env.trim(self.text, self.left_trim, self.right_trim)
        lead = self.text.find(text) if text else 0
        line = _line_of(self.token) + self.text[: max(lead, 0)].count("\n")
        context.env.cv_state.note(buffer, text, line, True)
        return buffer.write(text)


class _ContentTag(Content):
    node_class = _ContentNode


class _RawNode(RawNode):
    def render_to_output(self, context, buffer) -> int:
        src = self.token.source
        at = src.find(self.text, self.token.start) if self.text else -1
        line = src[: at if at >= 0 else self.token.start].count("\n") + 1
        context.env.cv_state.note(buffer, self.text, line, True)
        return buffer.write(self.text)


class _RawTag(RawTag):
    node_class = _RawNode


def _line_of(token) -> int:
    expr = getattr(token, "expression", None)
    if isinstance(expr, list) and expr and hasattr(expr[0], "index"):
        # an output's own start can lag behind after a comment; its first token is exact
        return token.source[: expr[0].index].count("\n") + 1
    return token.source[: token.start].count("\n") + 1


class _Buffer:
    def __init__(self) -> None:
        self.parts: list[str] = []

    def write(self, text: str) -> int:
        self.parts.append(text)
        return len(text)

    def getvalue(self) -> str:
        return "".join(self.parts)


class _IncludeTag(IncludeTag):
    node_class = _IncludeNode


class ProhibitedChar(Exception):
    def __init__(self, character: str, value: str):
        super().__init__(f"'{character}' is not a valid character for variable")
        self.character = character
        self.value = value


class _State:
    def __init__(self, prefix: str) -> None:
        self.prefix = prefix
        self.name: str | None = None
        self.records: list[dict[str, Any]] = []
        self.main: Any = None
        self.pieces: list[tuple[str, int, bool]] = []

    def note(self, buffer, text: str, line: int, multi: bool) -> None:
        if buffer is self.main and text:
            self.pieces.append((text, line, multi))


def _check_args(count: int):
    def validate(env, token, name, args):
        if len(args) != count or any(
            type(a).__name__ != "PositionalArgument" for a in args
        ):
            raise LiquidSyntaxError(
                f"{name} takes {count} unnamed argument(s)", token=token
            )
        if count == 1 and type(args[0].value).__name__ != "StringLiteral":
            raise LiquidSyntaxError(f"{name} takes a string", token=token)

    return validate


class _OutputNode(OutputNode):
    def render_to_output(self, context, buffer: TextIO) -> int:
        state: _State = context.env.cv_state
        left = getattr(self.expression, "left", None)
        path = getattr(left, "path", None)
        names = [getattr(f, "name", None) for f in getattr(self.expression, "filters", None) or []]
        ok = names in (["code_variable"], ["prohibited_chars", "code_variable"])
        state.name = (
            path[0]
            if ok and path and len(path) == 1 and isinstance(path[0], str)
            else None
        )
        try:
            tmp = _Buffer()
            n = super().render_to_output(context, tmp)
            state.note(buffer, tmp.getvalue(), _line_of(self.token), False)
            buffer.write(tmp.getvalue())
            return n
        except ProhibitedChar as error:
            if getattr(error, "include_line", None) is None:
                error.include_line = _line_of(self.token)  # type: ignore[attr-defined]
            raise
        finally:
            state.name = None


class _Output(Output):
    node_class = _OutputNode


def make_env(dirs: list[str], record: dict[str, str], state: _State) -> Environment:
    env = Environment(
        loader=_Loader(dirs, record), undefined=FalsyStrictUndefined
    )
    env.cv_state = state  # type: ignore[attr-defined]
    env.tags["include"] = _IncludeTag(env)
    env.tags["__OUTPUT"] = _Output(env)
    env.tags["__CONTENT"] = _ContentTag(env)
    env.tags["__RAW"] = _RawTag(env)

    def code_variable(value):
        name = state.name
        if name is None:
            return value
        placeholder = f"{state.prefix}{len(state.records):06d}"
        state.records.append(
            {
                "placeholder": placeholder,
                "name": name,
                "value": to_liquid_string(value),
            }
        )
        return placeholder

    def prohibited_chars(value, chars):
        text = to_liquid_string(value)
        for c in str(chars):
            if c in text:
                raise ProhibitedChar(c, text)
        return value

    code_variable.validate = _check_args(0)  # type: ignore[attr-defined]
    prohibited_chars.validate = _check_args(1)  # type: ignore[attr-defined]
    env.filters["code_variable"] = code_variable
    env.filters["prohibited_chars"] = prohibited_chars
    return env


def render(text: str, name: str, dirs: list[str]):
    """Return (rendered, record, error, kind, code_variables).

    kind: parse, render, utf8 or prohibited.
    """
    record: dict[str, str] = {}
    prefix = "ph"
    while prefix in text:
        prefix += "x"
    state = _State(prefix)
    env = make_env(dirs, record, state)
    try:
        template = env.from_string(text, name=name)
    except LiquidError as error:
        return None, record, error, "parse", None, []
    try:
        from io import StringIO

        from liquid2.context import RenderContext

        buf = StringIO()
        state.main = buf
        context = RenderContext(template, global_data=template.make_globals({}))
        template.render_with_context(context, buf)
        out = buf.getvalue()
        return out, record, None, "", state.records, _line_map(state.pieces)
    except TemplateNotUtf8 as error:
        return None, record, error, "utf8", None, []
    except ProhibitedChar as error:
        return None, record, error, "prohibited", None, []
    except LiquidError as error:
        return None, record, error, "render", None, []


def _line_map(pieces) -> list[int]:
    """Source line of each rendered line, by the piece holding its first char."""
    result: list[int] = []
    at_start = True
    for text, line, multi in pieces:
        cur = line
        for ch in text:
            if at_start:
                result.append(cur)
                at_start = False
            if ch == "\n":
                at_start = True
                if multi:
                    cur += 1
    return result
