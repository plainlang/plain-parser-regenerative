"""Builds the SectionTree of a rendered module."""

import io
import re
from typing import Any

import mistletoe
from mistletoe.block_token import (
    BlockCode,
    CodeFence,
    Heading,
    HtmlBlock,
    SetextHeading,
    List,
    ListItem,
    Paragraph,
    Quote,
    ThematicBreak,
)
from mistletoe.span_token import Link, Emphasis, EscapeSequence, Strong, HtmlSpan, RawText
from mistletoe.markdown_renderer import (
    BlankLine,
    LinkReferenceDefinitionBlock,
    MarkdownRenderer,
)

_SECTIONS = ("definitions", "implementation reqs", "test reqs", "functional specs")
_MARKER = re.compile(r"\*\*\*(.+)\*\*\*")
_TEST_SECTION = re.compile(r"[ \t]*\*\*\*(conformance tests|acceptance tests)\*\*\*[ \t]*")
_DEF_START = re.compile(r"- :[^:]+:")
_DEF_NEXT = re.compile(r"\s*,\s*(:[^:]+:)")
_CONCEPT_TOKEN = re.compile(r":[+\-.0-9A-Za-z_]+:")
_FUNC_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def _prune(token):
    children = getattr(token, "children", None)
    if children:
        token.children = [c for c in children if not isinstance(c, Quote)]
        for c in token.children:
            _prune(c)


_SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.\-]*:")


def _link_faults(link, text, target=None):
    """Names of the link checks the link fails, in order."""
    if target is None:
        target = link.target
    faults = []
    not_relative = bool(_SCHEME.match(target)) or target.startswith(("/", "\\"))
    if not_relative:
        faults.append("link-not-relative")
    plain = bool(text) and "`" not in text and "\n" not in text
    if plain:
        for c in link.children:
            if isinstance(c, RawText):
                if "`" in c.content or "\n" in c.content:
                    plain = False
            elif not isinstance(c, (EscapeSequence, HtmlSpan)) or (
                isinstance(c, EscapeSequence) and c.children[0].content == "`"
            ):
                plain = False
    if not plain:
        faults.append("link-text-empty-or-not-plain")
    if not not_relative and target.endswith(".plain"):
        faults.append("link-to-plain-file")
    if not not_relative and target and _clean(target) != target:
        faults.append("link-target-path-not-simplified")
    if plain and link.dest_type in ("full", "collapsed", "shortcut"):
        faults.append("link-in-unsupported-form")
    return faults


def _clean(target):
    parts = []
    for seg in target.split("/"):
        if seg in ("", "."):
            continue
        if seg == ".." and parts and parts[-1] != "..":
            parts.pop()
        else:
            parts.append(seg)
    return "/".join(parts) or "."


def _links(token, cvars, out, line=None):
    """Replace each Link below token by its code span, recording it in reading order."""
    kids = getattr(token, "children", None)
    if not kids:
        return
    line = getattr(token, "line_number", None) or line
    for i, c in enumerate(kids):
        if isinstance(c, Link):
            text = _text_nodes(c)
            for cv in cvars:
                text = text.replace(cv["placeholder"], str(cv["value"]))
            target = c.target
            for cv in cvars:
                target = target.replace(cv["placeholder"], str(cv["value"]))
            out.append({"text": text, "target": target, "_line": line, "_faults": _link_faults(c, text, target)})
            kids[i] = RawText("`[resource]" + text + "`")
        else:
            _links(c, cvars, out, line)


def _text(renderer, blocks, cvars, found=None):
    for b in blocks:
        _prune(b)
    links: list[dict[str, str]] = []
    for b in blocks:
        if not isinstance(b, Quote):
            _links(b, cvars, links)
    text = ""
    prev = None
    for b in blocks:
        if isinstance(b, Quote):
            continue
        part = renderer.render(b).strip("\n")
        if not part:
            continue
        if prev is not None:
            pl, bl = getattr(prev[0], "line_number", None), getattr(b, "line_number", None)
            tight = (
                isinstance(prev[0], Paragraph)
                and pl is not None
                and bl is not None
                and bl == pl + prev[1].count("\n") + 1
            )
            text += ("\n" if tight else "\n\n")
        text += part
        prev = (b, part)
    text = text.strip("\n")
    for lk in links:
        if found is not None:
            found.append((lk["text"], lk["target"], lk.pop("_line"), lk.pop("_faults")))
        else:
            lk.pop("_line"), lk.pop("_faults")
    used = []
    positions = []
    for cv in cvars:
        i = text.find(cv["placeholder"])
        if i >= 0:
            positions.append((i, cv))
    for _, cv in sorted(positions, key=lambda p: p[0]):
        text = text.replace(cv["placeholder"], "{{ " + cv["name"] + " }}")
        used.append({"name": cv["name"], "value": cv["value"]})
    return text, used, links


def _link_issues(found, issues, about):
    for text, target, line, faults in found:
        for name in faults:
            fields = {"text": text, "target": target} if name != "link-to-plain-file" else {"target": target}
            if name == "link-target-path-not-simplified":
                fields = {"target": target, "clean": _clean(target)}
            if name == "link-text-empty-or-not-plain":
                fields = {"target": target}
            issues.append((name, fields, dict(about), line))
    occ = [(t, ln, dict(about), list(f)) for _x, t, ln, f in found]
    found.clear()
    return occ


def _definition_issues(body, issues, about, line):
    m = _DEF_START.search(body)
    if m is None:
        issues.append(("definition-not-starting-with-concept", {"markdown": body}, dict(about), line))
        return
    names = [m.group(0)[2:]]
    pos = m.end()
    while True:
        n = _DEF_NEXT.match(body, pos)
        if n is None:
            break
        names.append(n.group(1))
        pos = n.end()
    for name in names:
        if not _CONCEPT_TOKEN.fullmatch(name):
            issues.append(("invalid-concept-name", {"candidate": name}, dict(about), line))


class _Entry(dict):
    """A tree item that remembers where it was read (not part of its value)."""

    raw_line = None
    occ = ()
    line = None
    file = None
    number = None


def _entry(text, used, extra=None, links=None):
    entry: dict[str, Any] = _Entry(markdown=text)
    if links:
        entry["linked_resources"] = links
    if extra:
        entry.update(extra)
    if used:
        entry["code_variables"] = used
    return entry


def _text_nodes(token) -> str:
    if isinstance(token, (RawText, HtmlSpan)):
        return token.content
    return "".join(_text_nodes(c) for c in getattr(token, "children", None) or [])


def _raw(block) -> str:
    if isinstance(block, (CodeFence, BlockCode, HtmlBlock)):
        return _text_nodes(block).removesuffix("\n")
    if isinstance(block, List):
        items = block.children
        return _text_nodes(items[0]) if items else ""
    if isinstance(block, ThematicBreak):
        return ""
    return _text_nodes(block)


def _marker_name(block) -> str | None:
    """The name between the asterisks when the paragraph is a section marker."""
    kids = block.children
    if len(kids) != 1 or not isinstance(kids[0], Emphasis):
        return None
    em = kids[0]
    if em.delimiter != "*" or len(em.children) != 1:
        return None
    strong = em.children[0]
    if not isinstance(strong, Strong) or strong.delimiter != "*":
        return None
    out = []
    for c in strong.children:
        if isinstance(c, (RawText, HtmlSpan)):
            out.append(c.content)
        elif isinstance(c, EscapeSequence):
            out.append(_text_nodes(c))
        else:
            return None
    return "".join(out) or None


def _mark_lazy(blocks, end, lines):
    """Flags each Quote whose span holds a lazy continuation line."""
    for i, b in enumerate(blocks):
        nxt = getattr(blocks[i + 1], "line_number", None) if i + 1 < len(blocks) else None
        stop = nxt or end
        if isinstance(b, Quote):
            start = b.line_number
            for n in range(start + 1, stop):
                l = lines[n - 1].strip() if n - 1 < len(lines) else ""
                if not l:
                    break
                if not l.startswith(">"):
                    b.lazy = n
                    break
        elif isinstance(b, List):
            _mark_lazy(b.children, stop, lines)
        elif isinstance(b, ListItem):
            _mark_lazy(b.children, stop, lines)


def build_tree(text: str, cvars: list[dict[str, Any]]):
    """Returns (tree, issues); an issue is (name, fields, about_extra, line)."""
    issues: list[tuple[str, dict, dict, int | None]] = []
    found: list = []
    for n, l in enumerate(text.split("\n"), 1):
        for cv in cvars:
            if cv.get("placeholder"):
                l = l.replace(cv["placeholder"], str(cv["value"]))
        m = _TEST_SECTION.fullmatch(l)
        if m:
            issues.append(("test-section-in-module", {"heading": m.group(1)}, {}, n))
    if issues:
        return {}, issues
    with MarkdownRenderer() as renderer:
        doc = mistletoe.Document(io.StringIO(text))
        _mark_lazy(doc.children, len(text.split("\n")) + 1, text.split("\n"))
        tree: dict[str, Any] = {}
        section = None
        unknown = False
        func = None
        count = 0
        counts: dict[str, int] = {}
        opened: set[str] = set()
        markers = 0
        seen_ids: set[str] = set()
        seen_heading = False
        any_heading = False
        fs_line = None

        def close_section():
            if section == "functional specs" and not any_heading:
                issues.append(
                    ("functional-specs-without-functionality", {}, {"section": section}, None)
                )

        def html_fault(block, line):
            lines = _text_nodes(block).removesuffix("\n").split("\n")
            for i, l in enumerate(lines):
                with MarkdownRenderer():
                    sub = mistletoe.Document(io.StringIO(l)).children
                sub = [b for b in sub if not isinstance(b, BlankLine)]
                if len(sub) != 1:
                    continue
                b = sub[0]
                if (isinstance(b, Heading) and b.level == 1) or (
                    isinstance(b, Paragraph) and _marker_name(b) is not None
                ):
                    issues.append(
                        ("line-inside-html-block", {}, about_for(), (line or 0) + i)
                    )
                    return

        in_item = False

        def about_for():
            a: dict[str, Any] = {}
            if section is not None:
                a["section"] = section
                if section == "functional specs":
                    if func is not None:
                        a["func_id"] = func["id"]
                elif count and in_item:
                    a["item"] = count
            return a

        def lazy_issue(b):
            issues.append(("line-joined-to-comment", {}, about_for(), b.lazy))

        def check_item(item):
            nonlocal in_item
            in_item = True
            try:
                _check_item(item)
            finally:
                in_item = False

        def _check_item(item):
            kids = item.children
            if not kids or isinstance(kids[0], Quote):
                issues.append(
                    (
                        "list-item-empty-or-starts-with-comment",
                        {},
                        about_for(),
                        getattr(item, "line_number", None),
                    )
                )
            for b in kids:
                if getattr(b, "lazy", False):
                    lazy_issue(b)
                if isinstance(b, SetextHeading):
                    issues.append(
                        (
                            "underlined-heading",
                            {"raw": _raw(b)},
                            about_for(),
                            getattr(b, "line_number", None),
                        )
                    )
            check_items(kids)

        def check_items(blocks):
            for b in blocks:
                if isinstance(b, List):
                    for item in b.children:
                        check_item(item)

        def close_func():
            nonlocal func
            if func is not None:
                if not any(not isinstance(b, Quote) for b in func["blocks"]):
                    issues.append(
                        (
                            "functionality-without-body",
                            {"func_id": func["id"]},
                            {"section": "functional specs", "func_id": func["id"]},
                            func["line"],
                        )
                    )
                body, used, links = _text(renderer, func["blocks"], cvars, found)
                occ = _link_issues(found, issues, {"section": "functional specs", "func_id": func["id"]})
                entry = _Entry(id=func["id"], markdown=body, linked_resources=links)
                entry.occ = occ
                entry.raw_line = func["line"]
                if used:
                    entry["code_variables"] = used
                entry["conformance_tests"] = []
                entry["acceptance_tests"] = []
                tree["functional specs"].append(entry)
                func = None

        for block in doc.children:
            if isinstance(block, BlankLine):
                continue
            line = getattr(block, "line_number", None)
            if getattr(block, "lazy", False):
                lazy_issue(block)
            if isinstance(block, Paragraph):
                name = _marker_name(block)
                if name is not None:
                    for cv in cvars:
                        name = name.replace(cv["placeholder"], cv["value"])
                    close_func()
                    close_section()
                    if section is not None:
                        counts[section] = count
                    markers += 1
                    if name in _SECTIONS:
                        if name in opened:
                            issues.append(
                                ("duplicate-section", {"heading": name}, about_for(), line)
                            )
                        elif name == "definitions" and markers > 1:
                            issues.append(
                                ("definitions-section-not-first", {}, about_for(), line)
                            )
                        opened.add(name)
                        count = counts.get(name, 0)
                        section = name
                        if name == "functional specs":
                            any_heading, fs_line = False, line
                        unknown = False
                        tree.setdefault(section, [])
                    else:
                        count = 0
                        issues.append(
                            ("unknown-section", {"heading": name}, about_for(), line)
                        )
                        section = None
                        unknown = True
                    continue
            if isinstance(block, HtmlBlock):
                html_fault(block, line)
            if section == "functional specs":
                if not any_heading and not isinstance(block, (Heading, Quote)):
                    issues.append(
                        ("content-before-first-functionality", {"raw": _raw(block)}, about_for(), line)
                    )
                if isinstance(block, Heading):
                    any_heading = True
                    heading = _text_nodes(block).strip()
                    for cv in cvars:
                        heading = heading.replace(cv["placeholder"], cv["value"])
                    fault = None
                    if func is not None and (block.level > 1 or not _FUNC_ID.fullmatch(heading)):
                        if not func["blocks"]:
                            func["blocks"].append(Quote([]) if False else block)
                        close_func()
                    if block.level > 1:
                        fault = ("heading-not-level-one", {"level": block.level, "raw": heading})
                    elif not _FUNC_ID.fullmatch(heading):
                        fault = ("invalid-func-id", {"raw": heading})
                    elif heading in seen_ids:
                        issues.append(
                            ("duplicate-func-id", {"func_id": heading}, {**about_for(), "func_id": heading}, line)
                        )
                    if fault:
                        issues.append((*fault, about_for(), line))
                    elif block.level == 1:
                        seen_ids.add(heading)
                        close_func()
                        seen_heading = True
                        func = {"id": heading, "blocks": [], "line": line}
                        continue
                if isinstance(block, SetextHeading) and seen_heading:
                    issues.append(
                        ("underlined-heading", {"raw": _raw(block)}, about_for(), line)
                    )
                if func is not None:
                    func["blocks"].append(block)
                check_items([block])
                continue
            if isinstance(block, List):
                if section is None and not unknown:
                    issues.append(
                        ("list-before-first-section", {"raw": _raw(block)}, {}, line)
                    )
                    check_items([block])
                elif section is not None:
                    for item in block.children:
                        count += 1
                        counts[section] = count
                        check_item(item)
                        body, used, links = _text(renderer, [item], cvars, found)
                        occ = _link_issues(found, issues, {"section": section, "item": count})
                        if section == "definitions":
                            dbody = body
                            for u in used:
                                dbody = dbody.replace("{{ " + u["name"] + " }}", u["value"], 1)
                            _definition_issues(dbody, issues, {"section": section, "item": count}, item.line_number)
                        new_entry = _entry(body, used, links=links)
                        new_entry.raw_line = item.line_number
                        new_entry.occ = occ
                        new_entry.number = count
                        tree[section].append(new_entry)
                else:
                    check_items([block])
                continue
            if isinstance(block, Heading) and not unknown:
                issues.append(
                    ("heading-outside-functional-specs", {"raw": _text_nodes(block).strip()}, about_for(), line)
                )
                continue
            if unknown or isinstance(block, (Heading, Quote, LinkReferenceDefinitionBlock)):
                continue
            if isinstance(block, Paragraph):
                issues.append(
                    ("text-outside-functional-specs", {"raw": _raw(block)}, about_for(), line)
                )
            else:
                issues.append(
                    ("block-outside-functional-specs", {"raw": _raw(block)}, about_for(), line)
                )
        close_func()
        close_section()
    return tree, issues
