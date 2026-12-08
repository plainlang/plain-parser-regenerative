"""Parser for ***plain specification files."""

import io
import os
import re
from dataclasses import dataclass
from typing import Any

import mistletoe
import yaml
from mistletoe.markdown_renderer import MarkdownRenderer
from liquid2.exceptions import TemplateNotFoundError, UndefinedError

from ._liquid import position, render
from ._messages import build_finding
from ._tree import _links, build_tree
from .concepts import sort_definitions

_LINK_NAMES = (
    "link-not-relative",
    "link-text-empty-or-not-plain",
    "link-to-plain-file",
    "link-target-path-not-simplified",
    "link-in-unsupported-form",
    "definition-not-starting-with-concept",
    "invalid-concept-name",
)


@dataclass
class Finding:
    name: str
    fields: dict[str, Any]
    about: dict[str, Any]
    message: str
    line: int | None


@dataclass
class ModuleResult:
    name: str
    frontmatter: dict[str, Any] | None
    text: str | None
    included_templates: dict[str, str] | None
    code_variables: list[dict[str, Any]] | None
    tree: dict[str, Any] | None
    findings: list[Finding]


@dataclass
class TestFileResult:
    module: str | None
    func_id: str | None
    conformance_tests: list[dict[str, Any]] | None
    acceptance_tests: list[dict[str, Any]] | None
    findings: list[Finding]


@dataclass
class ProjectResult:
    modules: list[dict[str, Any]] | None
    test_files: list[dict[str, Any]] | None
    resources: dict[str, dict[str, str]] | None
    findings: list[Finding]


_BLOB = re.compile(
    r"(?:data:[A-Za-z0-9.+_-]+/[A-Za-z0-9.+_-]+;base64,)?[A-Za-z0-9+/_-]{8192,}={0,2}"
)
_DELIMITER = re.compile(r"---[ \t]*")


class _DuplicateKey(yaml.YAMLError):
    pass


class _Loader(yaml.BaseLoader):
    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=True)
            if isinstance(key, (str, int)) and key in seen:
                raise _DuplicateKey(
                    f"duplicate key '{key}' at line {key_node.start_mark.line + 1}"
                )
            seen.add(key if isinstance(key, str) else repr(key))
        return super().construct_mapping(node, deep)


def _shape_faults(data: dict) -> list[tuple[str, dict[str, Any]]]:
    faults = []
    for key in ("exported_concepts", "required_concepts", "import", "requires"):
        value = data.get(key)
        if value is None or value == "" or value == []:
            continue
        if isinstance(value, str):
            value = [value]
        if not isinstance(value, list):
            faults.append(("frontmatter-value-not-list", {"directive": key}))
        elif key in ("import", "requires"):
            if any(not isinstance(e, str) or e == "" for e in value):
                faults.append(
                    ("import-or-requires-item-not-module-name", {"directive": key})
                )
        elif any(not isinstance(e, (str, dict)) for e in value):
            faults.append(("concept-list-item-not-text-or-mapping", {"directive": key}))
    return faults


_ENTRY_LINE = re.compile(r"- :[+\-.0-9A-Za-z_]+:")


def _entry_lines(entry: Any) -> list[str]:
    if isinstance(entry, str):
        return ["- " + entry]
    lines = []
    for key, value in entry.items():
        if isinstance(value, str) and value != "":
            lines.append(f"- {key}: {value}")
        else:
            lines.append(f"- {key}:")
    return lines


def _entry_faults(data: dict) -> list[tuple[str, dict[str, Any]]]:
    faults = []
    for key in ("exported_concepts", "required_concepts"):
        value = data.get(key)
        if isinstance(value, str) and value != "":
            value = [value]
        if not isinstance(value, list):
            continue
        for entry in value:
            if not isinstance(entry, (str, dict)):
                continue
            lines = _entry_lines(entry)
            if len(lines) == 1 and _ENTRY_LINE.fullmatch(lines[0]):
                continue
            faults.append(
                (
                    "concept-list-item-not-one-concept",
                    {"directive": key, "entry": lines[0] if lines else ""},
                )
            )
    return faults


def read_test_file(path: str, text: str, template_dirs: list[str]) -> TestFileResult:
    return _read_test_file(path, text, template_dirs, True)


def _read_test_file(
    path: str, text: str, template_dirs: list[str], read_body: bool
) -> TestFileResult:
    about = {"file": path}
    findings: list[Finding] = []

    def add(name: str, fields: dict[str, Any], line: int | None) -> None:
        findings.append(
            build_finding(Finding, name, fields, about, line, parts={"file": path})
        )

    lines = _split_lines(text)
    start = next((i for i, l in enumerate(lines) if l.strip() != ""), None)
    data: Any = None
    line = None
    body_start = 0
    if start is not None and _DELIMITER.fullmatch(lines[start]):
        end = next(
            (i for i in range(start + 1, len(lines)) if _DELIMITER.fullmatch(lines[i])),
            None,
        )
        if end is not None:
            line = start + 1
            body_start = end + 1
            try:
                data = yaml.load("\n".join(lines[start + 1 : end]), Loader=_Loader)
                if data is None:
                    data = {}
            except yaml.YAMLError as error:
                mark = getattr(error, "problem_mark", None)
                add(
                    "test-file-frontmatter-not-yaml",
                    {"yaml_error": str(error)},
                    start + 2 + mark.line if mark is not None else line,
                )
                data = False
    if data is not False and (
        not isinstance(data, dict) or "module" not in data or "func_id" not in data
    ):
        add("test-file-without-module-and-func-id", {}, line)
        data = data if isinstance(data, dict) else {}
    if data is False:
        data = {}
        yaml_failed = True
    else:
        yaml_failed = False
    values: dict[str, str] = {}
    for key in ("module", "func_id"):
        if yaml_failed:
            break
        if key not in data:
            continue
        value = data[key]
        if isinstance(value, str) and value.strip() != "":
            values[key] = value.strip()
        else:
            add("test-file-empty-frontmatter-key", {"key": key}, line)
    for key in data:
        if key not in ("module", "func_id"):
            add("test-file-unknown-frontmatter-key", {"key": key}, line)
    if not read_body:
        return TestFileResult(
            values.get("module"), values.get("func_id"), None, None, findings
        )
    body_lines = ["" if i < body_start else l for i, l in enumerate(lines)]
    rendered, _t, error, kind, cvars, line_map = render(
        "\n".join(body_lines), path, template_dirs
    )
    if error is not None:
        findings.append(_liquid_finding(error, kind, about))
        return TestFileResult(
            values.get("module"), values.get("func_id"), None, None, findings
        )
    structure, conformance, acceptance = _read_body(
        _split_lines(rendered), 0, line_map, cvars or []
    )
    for name, fields, extra, at in structure:
        findings.append(
            build_finding(
                Finding,
                name,
                fields,
                {**about, **extra},
                at,
                parts={"file": path},
            )
        )
    if structure:
        conformance = acceptance = None
    return TestFileResult(
        values.get("module"), values.get("func_id"), conformance, acceptance, findings
    )


_SECTION_NAMES = ("conformance tests", "acceptance tests")
_SCENARIO_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_SECTION_LINE = re.compile(r"\*\*\*(.*)\*\*\*")
_HEADING_LINE = re.compile(r"#(?: +(.*))?")
_FENCE = re.compile(r"( {0,3})(`{3,}|~{3,})")


_THEMATIC = re.compile(r" {0,3}([-*_])(?: *\1){2,} *")
_BULLET = re.compile(r" {0,3}[-+*] +\S")
_ORDERED_ONE = re.compile(r" {0,3}1[.)] +\S")
_HTML_INTERRUPT = re.compile(
    r" {0,3}(?:<(?:script|pre|style|textarea)(?:[ \t>]|$)|<!--|<\?|<![A-Za-z]|<!\[CDATA\["
    r"|</?(?:address|article|aside|base|basefont|blockquote|body|caption|center|col|colgroup"
    r"|dd|details|dialog|dir|div|dl|dt|fieldset|figcaption|figure|footer|form|frame|frameset"
    r"|h[1-6]|head|header|hr|html|iframe|legend|li|link|main|menu|menuitem|nav|noframes|ol"
    r"|optgroup|option|p|param|search|section|summary|table|tbody|td|tfoot|th|thead|title|tr"
    r"|track|ul)(?:[ \t]|/?>|$))",
    re.IGNORECASE,
)


def _may_follow_comment(line: str) -> bool:
    stripped = line.rstrip(" \t")
    return bool(
        stripped.strip() == ""
        or stripped.lstrip().startswith(">")
        or _HEADING_LINE.fullmatch(stripped)
        or _FENCE.match(line)
        or _THEMATIC.fullmatch(stripped)
        or _BULLET.match(line)
        or _ORDERED_ONE.match(line)
        or _HTML_INTERRUPT.match(line)
    )


def _read_body(lines, body_start, line_map, cvars):
    """Sections and scenarios of a test file body: (findings, conf, acc)."""
    found: list[tuple[str, dict, dict, int | None]] = []
    scenarios: dict[str, list[dict[str, Any]]] = {n: [] for n in _SECTION_NAMES}
    seen: list[str] = []
    section: str | None = None
    current: dict[str, Any] | None = None
    ids: set[str] = set()
    text_seen = False  # first text line of the preamble / section met
    fence: str | None = None
    unknown = False
    prev_comment = False
    fence_scenario: dict[str, Any] | None = None

    def sec_about() -> dict[str, Any]:
        return {"section": section} if section else {}

    for index in range(body_start, len(lines)):
        raw_line = lines[index]
        number = line_map[index] if index < len(line_map) else index + 1
        stripped = raw_line.rstrip(" \t")
        if fence is not None:
            if current is not None:
                current["lines"].append(raw_line)
            match = _FENCE.fullmatch(stripped)
            if match and match.group(2)[0] == fence[0] and len(match.group(2)) >= len(fence):
                fence = None
            continue
        is_comment = stripped.lstrip().startswith(">")
        joined = prev_comment and not _may_follow_comment(raw_line)
        prev_comment = is_comment
        mark = len(found)
        if joined:
            extra = dict(sec_about())
            if current is not None:
                extra["scenario_id"] = current["id"]
            found.append(("test-file-line-joined-to-comment", {}, extra, number))
            mark = len(found)
            if not stripped.startswith("***"):
                if current is not None and not is_comment:
                    current["lines"].append(raw_line)
                continue
        section_match = _SECTION_LINE.fullmatch(stripped)
        if section_match or stripped.startswith("***"):
            heading = section_match.group(1) if section_match else None
            if heading not in _SECTION_NAMES:
                unknown = True
                found.append(("unknown-test-file-section", {"raw": stripped}, sec_about(), number))
                if joined:
                    del found[mark:]
                continue
            if heading in seen:
                found.append(("duplicate-test-file-section", {"heading": heading}, sec_about(), number))
            elif heading == "acceptance tests" and "conformance tests" not in seen:
                found.append(("test-file-sections-out-of-order", {}, sec_about(), number))
            seen.append(heading)
            if joined:
                del found[mark:]
            section = heading
            current = None
            text_seen = False
            continue
        heading_match = _HEADING_LINE.fullmatch(stripped)
        if heading_match:
            sid = (heading_match.group(1) or "").strip()
            valid = _SCENARIO_ID.fullmatch(sid) is not None
            if section is None:
                extra = {"scenario_id": sid} if valid else {}
                found.append(("scenario-before-first-section", {"scenario_id": sid}, extra, number))
                current = None
                text_seen = True
                continue
            if not valid:
                found.append(("invalid-scenario-id", {"raw": sid}, sec_about(), number))
                current = {"id": sid, "lines": [], "nums": [], "line": number, "section": section, "invalid": True}
                scenarios[section].append(current)
                text_seen = True
                continue
            if sid in ids:
                found.append(("duplicate-scenario-id", {"scenario_id": sid}, {**sec_about(), "scenario_id": sid}, number))
            ids.add(sid)
            current = {"id": sid, "lines": [], "nums": [], "line": number, "section": section}
            scenarios[section].append(current)
            text_seen = True
            continue
        if is_comment:
            continue
        if stripped.strip() == "":
            if current is not None:
                current["lines"].append(raw_line)
                current["nums"].append(number)
            continue
        if current is None:
            if not text_seen:
                text_seen = True
                if section is None:
                    found.append(("content-before-first-test-file-section", {"raw": stripped}, {}, number))
                else:
                    found.append(("content-before-first-scenario", {"heading": section, "raw": stripped}, sec_about(), number))
            continue
        current["lines"].append(raw_line)
        current["nums"].append(number)
        match = _FENCE.match(raw_line)
        if match:
            fence = match.group(2)
            fence_scenario = current
    if fence is not None and fence_scenario is not None:
        found.append(
            (
                "scenario-code-block-not-closed",
                {"scenario_id": fence_scenario["id"]},
                {"section": fence_scenario["section"], "scenario_id": fence_scenario["id"]},
                fence_scenario["line"],
            )
        )
    if not unknown and fence is None:
        for name in _SECTION_NAMES:
            if name not in seen and not (name == "conformance tests" and "acceptance tests" in seen):
                found.append(("missing-test-file-section", {"heading": name}, {}, None))
    out: dict[str, list[dict[str, Any]]] = {}
    for name, items in scenarios.items():
        built = [_scenario(item, cvars) for item in items]
        out[name] = [sc for item, sc in zip(items, built) if not item.get("invalid")]
        for item, sc in zip(items, built):
            if sc["text"] == "":
                found.append(
                    (
                        "scenario-without-text",
                        {"scenario_id": item["id"]},
                        {"section": name} if item.get("invalid") else {"section": name, "scenario_id": item["id"]},
                        item["line"],
                    )
                )
    return found, out["conformance tests"], out["acceptance tests"]


def _markdown(text: str, cvars=(), links=None, occ=None) -> str:
    if text.strip() == "":
        return ""
    with MarkdownRenderer() as renderer:
        document = mistletoe.Document(io.StringIO(text + "\n"))
        found: list[dict] = []
        _links(document, cvars, found)
        if links is not None:
            links.extend({"text": f["text"], "target": f["target"]} for f in found)
        if occ is not None:
            occ.extend((f["text"], f["target"], f["_line"], f["_faults"]) for f in found)
        return renderer.render(document).strip("\n")


class _Scn(dict):
    """A scenario dict carrying .occ: (text, target, file line, faults) per link."""

    occ: list = []
    line: int | None = None


def _scenario(item: dict, cvars: list[dict]) -> dict[str, Any]:
    linked: list[dict] = []
    occ: list = []
    joined = "\n".join(item["lines"])
    lead = len(joined) - len(joined.lstrip("\n"))
    text = _markdown(joined.strip("\n"), cvars, linked, occ)
    used = []
    hits = sorted(
        (text.find(cv["placeholder"]), n)
        for n, cv in enumerate(cvars)
        if cv["placeholder"] in text
    )
    for _, n in hits:
        used.append({"name": cvars[n]["name"], "value": cvars[n]["value"]})
    for cv in cvars:
        text = text.replace(cv["placeholder"], "{{ " + cv["name"] + " }}")
    nums = item.get("nums") or []
    result: dict[str, Any] = _Scn(id=item["id"], text=text, linked_resources=linked)
    result.occ = [
        (t, g, nums[lead + ln - 1] if ln and 0 <= lead + ln - 1 < len(nums) else item["line"], f)
        for t, g, ln, f in occ
    ]
    result.line = item["line"]
    if used:
        result["code_variables"] = used
    return result


def _split_lines(text: str) -> list[str]:
    return re.split(r"\r\n|\r|\n", text)


def read_module(path: str, text: str, template_dirs: list[str]) -> ModuleResult:
    return _read_module(path, text, template_dirs, None)


def _read_module(path, text, template_dirs, label) -> ModuleResult:
    file_name = label or re.split(r"[\\/]", path)[-1]
    name = file_name[: -len(".plain")] if file_name.endswith(".plain") else file_name
    about = {"file": file_name}
    findings: list[Finding] = []

    for match in _BLOB.finditer(text):
        line = len(_split_lines(text[: match.start()]))
        findings.append(
            build_finding(
                Finding,
                "base64-data-in-plain-file",
                {"length": len(match.group())},
                about,
                line,
                parts={"file": file_name},
            )
        )

    lines = _split_lines(text)
    frontmatter: dict[str, Any] | None = {}
    start = next((i for i, l in enumerate(lines) if l.strip() != ""), None)
    if start is not None and _DELIMITER.fullmatch(lines[start]):
        end = next(
            (i for i in range(start + 1, len(lines)) if _DELIMITER.fullmatch(lines[i])),
            None,
        )
        if end is not None:
            body = "\n".join(lines[start + 1 : end])
            error_line = None
            try:
                data = yaml.load(body, Loader=_Loader)
                if data is None:
                    data = {}
                if isinstance(data, dict):
                    frontmatter = data
                    for fname, ffields in _shape_faults(data) + _entry_faults(data):
                        findings.append(
                            build_finding(
                                Finding,
                                fname,
                                ffields,
                                about,
                                start + 1,
                                parts={"module": name},
                            )
                        )
                else:
                    frontmatter = None
                    findings.append(
                        build_finding(
                            Finding, "frontmatter-not-mapping", {}, about, start + 1
                        )
                    )
            except yaml.YAMLError as error:
                frontmatter = None
                mark = getattr(error, "problem_mark", None)
                if mark is not None:
                    error_line = start + 1 + mark.line + 1
                findings.append(
                    build_finding(
                        Finding,
                        "frontmatter-not-yaml",
                        {"yaml_error": str(error)},
                        about,
                        error_line or start + 1,
                    )
                )
            lines = [
                "" if start <= i <= end else l for i, l in enumerate(lines)
            ]

    rendered, templates, error, kind, cvars, line_map = render(
        "\n".join(lines), about["file"].removesuffix(".plain"), template_dirs
    )
    if error is not None:
        findings.append(_liquid_finding(error, kind, about))

    tree = None
    if rendered is not None:
        tree, issues = build_tree(rendered, cvars or [])
        for issue_name, issue_fields, extra, issue_line in issues:
            if issue_line is not None and 1 <= issue_line <= len(line_map):
                issue_line = line_map[issue_line - 1]
            for k, v in list(issue_fields.items()):
                if isinstance(v, str):
                    for cv in cvars or []:
                        v = v.replace(cv["placeholder"], cv["value"])
                    issue_fields[k] = v
            findings.append(
                build_finding(
                    Finding,
                    issue_name,
                    issue_fields,
                    {**about, **extra},
                    issue_line,
                    parts={"file": file_name},
                )
            )
        for sec in tree.values():
            for ent in sec:
                rl = getattr(ent, "raw_line", None)
                if rl is not None and 1 <= rl <= len(line_map):
                    rl = line_map[rl - 1]
                ent.line = rl
                ent.occ = [
                    (t, line_map[ln - 1] if ln is not None and 1 <= ln <= len(line_map) else ln, a, f)
                    for t, ln, a, f in getattr(ent, "occ", ())
                ]
                ent.file = about["file"]
        if any(i[0] not in _LINK_NAMES for i in issues):
            tree = None
            findings[:] = [f for f in findings if f.name not in _LINK_NAMES]

    return ModuleResult(
        name=name,
        frontmatter=frontmatter,
        text=rendered,
        included_templates=templates,
        code_variables=cvars,
        tree=tree,
        findings=findings,
    )


def _liquid_finding(error, kind: str, about: dict[str, Any]) -> Finding:
    include_line = getattr(error, "include_line", None)
    if kind == "prohibited":
        return build_finding(
            Finding,
            "prohibited-character-in-value",
            {"character": error.character, "value": error.value},
            about,
            include_line,
        )
    if kind == "utf8":
        return build_finding(
            Finding,
            "template-not-utf8",
            {"template": error.template, "decode_error": error.decode_error},
            about,
            include_line,
        )
    if isinstance(error, UndefinedError):
        name, fields = "undefined-liquid-variable", {}
    elif isinstance(error, TemplateNotFoundError):
        name, fields = "included-template-not-found", {}
    else:
        name = (
            "invalid-liquid"
            if kind == "parse" or getattr(error, "parse_phase", False)
            else "liquid-render-error"
        )
        fields = {}
    line, column = position(error)
    fields["engine_message"] = str(error.message)
    if name == "included-template-not-found":
        fields["template"] = str(error.message)
    elif error.template_name:
        fields["template"] = error.template_name
    if name in ("invalid-liquid", "liquid-render-error"):
        if line is not None:
            fields["line"], fields["column"] = line, column
    if include_line is None:
        include_line = line
    return build_finding(Finding, name, fields, about, include_line)


def read_project(
    path: str,
    template_dirs: list[str],
    tests_folders: list[str],
    require_test_files: bool,
    load_linked_files: bool,
) -> ProjectResult:
    import os

    file_name = os.path.basename(path)
    if not file_name.endswith(".plain") or file_name == ".plain":
        suffix = "" if file_name == ".plain" else os.path.splitext(file_name)[1]
        finding = build_finding(
            Finding,
            "file-extension-not-plain",
            {"suffix": suffix},
            {"file": file_name},
        )
        return ProjectResult(None, None, None, [finding])
    name = file_name[: -len(".plain")]
    found = None
    for directory in template_dirs:
        candidate = os.path.join(directory, name + ".plain")
        if os.path.isfile(candidate):
            found = candidate
            break
    if found is None:
        finding = build_finding(
            Finding, "module-not-found", {"module": name}, {"file": file_name}
        )
        return ProjectResult(None, None, None, [finding])
    with open(found, "rb") as handle:
        raw = handle.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        finding = build_finding(
            Finding, "file-not-utf8", {}, {"file": file_name}
        )
        return ProjectResult(None, None, None, [finding])
    result = read_module(found, text, template_dirs)
    findings = list(result.findings)
    ctx = _Ctx(template_dirs, findings)
    ctx.cache[os.path.abspath(found)] = result
    modules: list[dict[str, Any]] = []
    chain_seen: set[str] = set()

    def visit(res, key, label, display):
        if key in chain_seen:
            return
        chain_seen.add(key)
        reqs = _entries(res.frontmatter, "requires")
        before = len(findings)
        _line_check(ctx, res, label, reqs, findings)
        if len(findings) != before or _requires_unreadable(res):
            walk_fault.append(True)
        if key != entry_key_ and _unmerged(ctx, res, key, set()):
            walk_fault.append(True)
        for req in reqs:
            loaded = ctx.load(req)
            if loaded is not None:
                if loaded[0].tree is None:
                    walk_fault.append(True)
                if ctx.req_reaches(loaded[1], key, set()):
                    walk_fault.append(True)
                    findings.append(
                        build_finding(
                            Finding, "circular-requires", {"module": req},
                            {"file": label},
                        )
                    )
                visit(loaded[0], loaded[1], req + ".plain", req)
            else:
                walk_fault.append(True)
                if ctx.locate(req) is None:
                    findings.append(
                        build_finding(
                            Finding, "module-not-found", {"module": req},
                            {"file": label},
                        )
                    )
        tree = res.tree
        if res.frontmatter:
            merged = _merge_imports(res.frontmatter, ctx, {key}, key, label)
            if tree is not None and merged:
                tree = _merge_trees(merged, tree)
            elif tree is None and merged:
                extra_trees.extend(merged)
        entry: dict[str, Any] = {"name": display}
        if tree is not None:
            entry["tree"] = tree
        modules.append(entry)
        chain.append((key, label, res, tree))
        reqs_of[key] = reqs

    chain: list = []
    extra_trees: list = []
    walk_fault: list = []
    reqs_of: dict[str, list] = {}
    entry_key = os.path.abspath(found)
    entry_key_ = entry_key
    visit(result, entry_key, file_name, result.name)
    if not walk_fault:
        _receive_definitions(ctx, chain, modules, reqs_of)
    _chain_checks(ctx, result, entry_key, file_name, chain, findings)
    if not walk_fault:
        _concept_checks(
            ctx,
            [(k, l, r, m.get("tree") if m.get("tree") is not None else t) for (k, l, r, t), m in zip(chain, modules)],
            [t for (_k, _l, _r, t) in chain],
            findings,
        )
        _use_checks(ctx, chain, modules, reqs_of, findings)
    for m in modules:
        t = m.get("tree")
        if t and t.get("definitions"):
            t["definitions"] = sort_definitions(t)
    uniq: list = []
    for f in findings:
        if f.name in ("undefined-concept", "link-target-not-found", "link-target-is-folder", "link-target-outside-project-folders") or not any(
            (f.name, f.fields, f.about, f.line) == (g.name, g.fields, g.about, g.line)
            for g in uniq
        ):
            uniq.append(f)
    findings[:] = uniq
    test_files = None
    if tests_folders:
        test_files = _read_test_files(
            os.path.dirname(found), tests_folders, template_dirs, modules, findings, not walk_fault,
            {d for (k, _l, r, _t), d in zip(chain, [m["name"] for m in modules])
             if _unmerged(ctx, r, k, set())},
        )
    _link_collection(
        [(k, l, r, m.get("tree") if m.get("tree") is not None else t) for (k, l, r, t), m in zip(chain, modules)],
        findings,
    )
    if require_test_files and not walk_fault:
        bound = {(t["module"], t["func_id"]) for t in (test_files or [])}
        for (_k, label, _r, _t), m in zip(chain, modules):
            for fn in (m.get("tree") or {}).get("functional specs", []):
                if (m["name"], fn["id"]) in bound:
                    continue
                findings.append(build_finding(
                    Finding, "functionality-without-test-file", {},
                    {"file": getattr(fn, "file", None) or label,
                     "section": "functional specs", "func_id": fn["id"]},
                    getattr(fn, "line", None),
                ))
    resources = _locate_links(
        os.path.dirname(found), template_dirs,
        list(modules) + [{"tree": t} for t in extra_trees], findings
    )
    if load_linked_files:
        _load_linked(os.path.dirname(found), resources, findings)
    if not resources and not tests_folders:
        resources = None
    if walk_fault:
        modules = None
    return ProjectResult(modules, test_files, resources, findings)


def _scenario_links(name, res, dirs, findings):
    import os

    for section, scs in (
        ("conformance tests", res.conformance_tests or []),
        ("acceptance tests", res.acceptance_tests or []),
    ):
        for sc in scs:
            for text, target, line, faults in getattr(sc, "occ", ()):
                about = {"file": name, "section": section, "scenario_id": sc["id"]}
                where = f" in test plain file '{name}', scenario `{sc['id']}`"
                extra = {"file": name, "scenario_id": sc["id"]}

                def add(n, fields):
                    findings.append(build_finding(
                        Finding, n, {**fields, **extra}, about, line,
                        parts={"where": where, **(
                            {"directory_lines": "\n".join(
                                f"  {i}. {d}" for i, d in enumerate(dirs, 1))}
                            if n == "link-target-not-found" else {})},
                    ))

                for n in faults:
                    if n == "link-target-path-not-simplified":
                        from ._tree import _clean

                        add(n, {"target": target, "clean": _clean(target)})
                    elif n in ("link-text-empty-or-not-plain", "link-to-plain-file"):
                        add(n, {"target": target})
                    else:
                        add(n, {"text": text, "target": target})
                if any(f in _NOT_LOCATED for f in faults):
                    continue
                loc = _locate(target, dirs)
                if loc[0] == "missing":
                    add("link-target-not-found", {"target": target, "directories": list(dirs)})
                elif loc[0] in ("folder", "outside"):
                    add("link-target-is-folder" if loc[0] == "folder"
                        else "link-target-outside-project-folders",
                        {"target": target, "path": loc[1]})


def _load_linked(base, resources, findings):
    for target, entry in resources.items():
        path = entry["path"]
        about = {"file": path}
        try:
            with open(os.path.join(base, path), "rb") as handle:
                raw = handle.read()
        except OSError:
            findings.append(build_finding(Finding, "linked-file-no-longer-there", {"target": target}, about))
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            findings.append(build_finding(Finding, "linked-file-not-text", {"target": target}, about))
            continue
        for match in _BLOB.finditer(text):
            findings.append(build_finding(
                Finding, "base64-data-in-linked-file",
                {"target": target, "length": len(match.group())}, about))
        entry["text"] = text


def _walk_plain(folder):
    import os

    files, dirs = [], []
    try:
        entries = list(os.scandir(folder))
    except OSError:
        return
    for e in entries:
        if e.is_dir(follow_symlinks=False):
            dirs.append(e.name)
        elif e.is_file() and e.name.endswith(".plain"):
            files.append(e.name)
    for n in sorted(files):
        yield os.path.join(folder, n)
    for n in sorted(dirs):
        yield from _walk_plain(os.path.join(folder, n))


def _read_test_files(base, folders, template_dirs, modules, findings, bind=True, unmerged=()):
    import os
    from .concepts import undefined_concepts

    out: list[dict[str, Any]] = []
    first_use: dict[tuple, str] = {}
    for folder in folders:
        if not os.path.isdir(folder):
            continue
        for full in _walk_plain(folder):
            name = os.path.relpath(full, base).replace(os.sep, "/")
            with open(full, "rb") as handle:
                raw = handle.read()
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                findings.append(build_finding(Finding, "file-not-utf8", {}, {"file": name}))
                continue
            blobs = list(_BLOB.finditer(text))
            for match in blobs:
                findings.append(
                    build_finding(
                        Finding,
                        "base64-data-in-plain-file",
                        {"length": len(match.group())},
                        {"file": name},
                        len(_split_lines(text[: match.start()])),
                        parts={"file": name},
                    )
                )
            peek = _read_test_file(name, text, template_dirs, False)
            known = bind and peek.module in {m["name"] for m in modules}
            res = read_test_file(name, text, template_dirs) if known else peek
            findings.extend(res.findings)
            if not known or res.func_id is None:
                continue
            for m in modules:
                if m["name"] != res.module:
                    continue
                if m.get("tree") is None:
                    break
                for fn in m["tree"].get("functional specs", []):
                    if fn.get("id") == res.func_id:
                        _scenario_links(
                            name, res, template_dirs, findings
                        )
                        _scenario_checks(
                            name, res, m, fn, unmerged, first_use, findings,
                            undefined_concepts,
                        )
                        fn.setdefault("conformance_tests", []).extend(
                            res.conformance_tests or []
                        )
                        fn.setdefault("acceptance_tests", []).extend(
                            res.acceptance_tests or []
                        )
                        out.append(
                            {"name": name, "module": res.module, "func_id": res.func_id}
                        )
                        break
                else:
                    _scenario_links(name, res, template_dirs, findings)
                    _scenario_checks(
                        name, res, m, {"id": res.func_id}, unmerged, first_use,
                        findings, undefined_concepts,
                    )
                    findings.append(
                        build_finding(
                            Finding,
                            "test-file-for-missing-functionality",
                            {"file": name, "module": res.module, "func_id": res.func_id},
                            {"file": name},
                            None,
                            parts={},
                        )
                    )
                break
    return out


def _scenario_checks(name, res, mod, fn, unmerged, first_use, findings, undefined_concepts):
    for section, scs in (
        ("conformance tests", res.conformance_tests or []),
        ("acceptance tests", res.acceptance_tests or []),
    ):
        for sc in scs:
            about = {"file": name, "section": section, "scenario_id": sc["id"]}
            line = getattr(sc, "line", None)
            if mod["name"] not in unmerged:
                text = sc["text"]
                for cv in sc.get("code_variables") or []:
                    v = cv["value"]
                    text = text.replace(
                        "{{ " + cv["name"] + " }}", v if isinstance(v, str) else str(v)
                    )
                for concept in undefined_concepts(text, mod["tree"]):
                    findings.append(build_finding(
                        Finding, "undefined-concept-in-scenario",
                        {"concept": concept, "module": mod["name"]}, about, line,
                    ))
            key = (mod["name"], fn["id"], sc["id"])
            if key in first_use and first_use[key] != name:
                findings.append(build_finding(
                    Finding, "duplicate-scenario-id-across-files",
                    {"module": mod["name"], "func_id": fn["id"],
                     "first_file": first_use[key]}, about, line,
                ))
            else:
                first_use.setdefault(key, name)


class _Ctx:
    def __init__(self, template_dirs, findings):
        self.dirs = template_dirs
        self.findings = findings
        self.cache: dict[str, Any] = {}
        self.labels: dict[str, str] = {}

    def locate(self, entry):
        import os

        for directory in self.dirs:
            candidate = os.path.join(directory, entry + ".plain")
            if os.path.isfile(candidate):
                return candidate
        return None

    def load(self, entry):
        """Return (result, key) for a module entry, reading it once; None if absent."""
        import os

        located = self.locate(entry)
        if located is None:
            return None
        key = os.path.abspath(located)
        if key not in self.cache:
            label = entry + ".plain"
            with open(located, "rb") as handle:
                raw = handle.read()
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                self.findings.append(
                    build_finding(Finding, "file-not-utf8", {}, {"file": label})
                )
                self.cache[key] = None
            else:
                sub = _read_module(located, text, self.dirs, label)
                self.findings.extend(sub.findings)
                self.cache[key] = sub
                self.labels[key] = label
        sub = self.cache[key]
        return None if sub is None else (sub, key)

    def req_reaches(self, start_key, target_key, visited):
        if start_key == target_key:
            return True
        if start_key in visited:
            return False
        visited.add(start_key)
        res = self.cache.get(start_key)
        for entry in _entries(res.frontmatter if res else None, "requires"):
            loaded = self.load(entry)
            if loaded and self.req_reaches(loaded[1], target_key, visited):
                return True
        return False

    def reaches(self, start_key, target_key, visited):
        if start_key == target_key:
            return True
        if start_key in visited:
            return False
        visited.add(start_key)
        res = self.cache.get(start_key)
        for entry in _entries(res.frontmatter if res else None, "import"):
            loaded = self.load(entry)
            if loaded and self.reaches(loaded[1], target_key, visited):
                return True
        return False


_LIST_SECTIONS = ("definitions", "implementation reqs", "test reqs")


def _entries(frontmatter, key) -> list[str]:
    if not frontmatter:
        return []
    value = frontmatter.get(key)
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    return [v for v in value if isinstance(v, str) and v != ""]


def _merge_imports(frontmatter, ctx, seen, holder_key, holder) -> list[dict]:
    trees: list[dict] = []
    for entry in _entries(frontmatter, "import"):
        loaded = ctx.load(entry)
        if loaded is None:
            if ctx.locate(entry) is None:
                ctx.findings.append(
                    build_finding(
                        Finding, "module-not-found", {"module": entry},
                        {"file": holder},
                    )
                )
            continue
        sub, key = loaded
        if ctx.reaches(key, holder_key, set()):
            ctx.findings.append(
                build_finding(
                    Finding, "circular-import", {"module": entry}, {"file": holder}
                )
            )
            walked = ctx.__dict__.setdefault("walked", set())
            if key not in walked and key != holder_key:
                walked.add(key)
                _merge_imports(sub.frontmatter, ctx, {key}, key, entry + ".plain")
            circular = True
        else:
            circular = False
        if sub.tree is not None and "functional specs" in sub.tree:
            ctx.findings.append(
                build_finding(
                    Finding,
                    "imported-module-with-functional-specs",
                    {"module": entry},
                    {"file": holder},
                )
            )
        if circular or key in seen:
            continue
        seen.add(key)
        if sub.frontmatter:
            trees.extend(
                _merge_imports(sub.frontmatter, ctx, seen, key, entry + ".plain")
            )
        if sub.tree is not None:
            trees.append(sub.tree)
    return trees


def _merge_trees(imported: list[dict], own: dict) -> dict:
    out: dict[str, Any] = {}
    for section in _LIST_SECTIONS:
        items = [i for t in imported for i in t.get(section, [])]
        if section in own:
            items += own[section]
        elif not items and not any(section in t for t in imported):
            continue
        out[section] = items
    if "functional specs" in own:
        out["functional specs"] = own["functional specs"]
    return out


def _unmerged(ctx, res, key, visited) -> bool:
    """True when an import of the module, or of one it imports, cannot be merged."""
    if key in visited:
        return False
    visited.add(key)
    fm = res.frontmatter
    if fm is None:
        return True
    value = fm.get("import")
    if value is None or value == "" or value == []:
        return False
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return True
    for entry in value:
        if not isinstance(entry, str) or entry == "":
            return True
        loaded = ctx.load(entry)
        if loaded is None or loaded[0].tree is None:
            return True
        if ctx.reaches(loaded[1], key, set()):
            return True
        if _unmerged(ctx, loaded[0], loaded[1], visited):
            return True
    return False


def _import_defs(ctx, res, key, seen, out) -> None:
    for entry in _entries(res.frontmatter, "import"):
        loaded = ctx.load(entry)
        if loaded is None or loaded[1] in seen:
            continue
        seen.add(loaded[1])
        _import_defs(ctx, loaded[0], loaded[1], seen, out)
        if loaded[0].tree is not None:
            out.append(loaded[0].tree)


def _line_check(ctx, res, label, reqs, findings) -> None:
    """requires-chain: the entries of one list must lie on one ancestor path."""
    if len(reqs) < 2:
        return
    keys = []
    for req in reqs:
        loaded = ctx.load(req)
        if loaded is None:
            return
        fm = loaded[0].frontmatter
        if fm is None:
            return
        value = fm.get("requires")
        if value is not None and not isinstance(value, (str, list)):
            return
        if isinstance(value, list) and any(
            not isinstance(v, str) or v == "" for v in value
        ):
            return
        keys.append(loaded[1])
    for i in range(1, len(keys)):
        if not any(
            ctx.req_reaches(keys[i], keys[j], set())
            or ctx.req_reaches(keys[j], keys[i], set())
            for j in range(i)
        ):
            findings.append(
                build_finding(
                    Finding, "required-modules-not-in-one-line",
                    {"module": reqs[i]}, {"file": label},
                )
            )
            return


def _chain_checks(ctx, entry_res, entry_key, entry_label, chain, findings) -> None:
    from .concepts import _PREDEFINED, _defined

    mods = [(entry_key, entry_label, entry_res)]
    for k, r in list(ctx.cache.items()):
        if r is not None and k != entry_key:
            mods.append((k, ctx.labels.get(k, r.name + ".plain"), r))
    for key, label, res in mods:
        fm = res.frontmatter
        if not fm:
            continue
        exported = fm.get("exported_concepts")
        if isinstance(exported, str) and exported != "":
            exported = [exported]
        if not isinstance(exported, list):
            continue
        module = label[: -len(".plain")] if label.endswith(".plain") else label
        defined = None
        skip_undefined = res.tree is None
        if not skip_undefined:
            skip_undefined = _unmerged(ctx, res, key, set())
        if not skip_undefined:
            trees = []
            _import_defs(ctx, res, key, {key}, trees)
            trees.append(res.tree)
            defined = set().union(*(_defined(t) for t in trees))
        for e in exported:
            if not isinstance(e, (str, dict)):
                continue
            lines = _entry_lines(e)
            if len(lines) != 1 or not _ENTRY_LINE.fullmatch(lines[0]):
                continue
            concept = lines[0][2:]
            if concept in _PREDEFINED:
                name = "predefined-concept-exported"
            elif defined is not None and concept not in defined:
                name = "undefined-concept-exported"
            else:
                continue
            findings.append(
                build_finding(
                    Finding, name, {"concept": concept}, {"file": label},
                    parts={"module": module},
                )
            )
    for key, label, res, tree in chain:
        if tree is None:
            continue
        module = label[: -len(".plain")] if label.endswith(".plain") else label
        if not tree.get("functional specs"):
            name = "missing-functional-specs"
        elif not tree.get("implementation reqs") and not _unmerged(
            ctx, res, key, set()
        ):
            name = "missing-implementation-reqs"
        else:
            continue
        findings.append(
            build_finding(Finding, name, {}, {"file": label}, parts={"module": module})
        )


def _requires_unreadable(res) -> bool:
    fm = res.frontmatter
    if fm is None:
        return True
    value = fm.get("requires")
    if value is None or isinstance(value, str):
        return False
    if not isinstance(value, list):
        return True
    return any(not isinstance(v, str) or v == "" for v in value)


def _receive_definitions(ctx, chain, modules, reqs_of) -> None:
    """Add to each chain module the exported definition items of its required modules."""
    from .concepts import _defined

    pre = {key: tree for key, _l, _r, tree in chain}
    for idx, (key, _label, res, tree) in enumerate(chain):
        if tree is None:
            continue
        added: list[dict] = []
        for req in reqs_of.get(key, []):
            loaded = ctx.load(req)
            src = pre.get(loaded[1]) if loaded else None
            fm = loaded[0].frontmatter if loaded else None
            if src is None or not fm:
                continue
            exported = fm.get("exported_concepts")
            if isinstance(exported, str):
                exported = [exported]
            for e in exported if isinstance(exported, list) else []:
                lines = _entry_lines(e) if isinstance(e, (str, dict)) else []
                if len(lines) != 1 or not _ENTRY_LINE.fullmatch(lines[0]):
                    continue
                concept = lines[0][2:]
                for item in src.get("definitions") or []:
                    if concept in _defined({"definitions": [item]}) and item not in (
                        tree.get("definitions") or []
                    ) and item not in added:
                        added.append(item)
        if added:
            new = dict(tree)
            new["definitions"] = list(tree.get("definitions") or []) + added
            ordered = {}
            for sec in ("definitions", "implementation reqs", "test reqs", "functional specs"):
                if sec in new:
                    ordered[sec] = new[sec]
            modules[idx]["tree"] = ordered


def _link_collection(chain, findings) -> None:
    for _key, label, _res, tree in chain:
        if tree is None:
            continue
        pairs: list[tuple[str, str]] = []
        for section in ("definitions", "implementation reqs", "test reqs"):
            for item in tree.get(section) or []:
                for k in item.get("linked_resources") or []:
                    pairs.append((k["text"], k["target"]))
        for item in tree.get("functional specs") or []:
            for k in item.get("linked_resources") or []:
                pairs.append((k["text"], k["target"]))
            for sk in ("conformance_tests", "acceptance_tests"):
                for sc in item.get(sk) or []:
                    for k in sc.get("linked_resources") or []:
                        pairs.append((k["text"], k["target"]))
        distinct = list(dict.fromkeys(pairs))
        for text, target in distinct:
            if len({t for x, t in distinct if x == text}) > 1:
                findings.append(
                    build_finding(
                        Finding, "same-link-text-for-two-files",
                        {"target": target, "text": text}, {"file": label},
                    )
                )
            if len({x for x, t in distinct if t == target}) > 1:
                findings.append(
                    build_finding(
                        Finding, "same-file-under-two-link-texts",
                        {"text": text, "target": target}, {"file": label},
                    )
                )


def _required_of(ctx, res, key, seen, out) -> None:
    """Concepts required by the imports of a module (depth-first), in order."""
    for entry in _entries(res.frontmatter, "import"):
        loaded = ctx.load(entry)
        if loaded is None or loaded[1] in seen:
            continue
        seen.add(loaded[1])
        _required_of(ctx, loaded[0], loaded[1], seen, out)
        fm = loaded[0].frontmatter or {}
        value = fm.get("required_concepts")
        if isinstance(value, str) and value != "":
            value = [value]
        for e in value if isinstance(value, list) else []:
            if not isinstance(e, (str, dict)):
                continue
            lines = _entry_lines(e)
            if len(lines) == 1 and _ENTRY_LINE.fullmatch(lines[0]):
                out.append(lines[0][2:])


def _concept_checks(ctx, received, plain, findings) -> None:
    """duplicate-concepts and required-concepts, per chain module."""
    from .concepts import _PREDEFINED, _defined_list

    for (key, label, res, full), own in zip(received, plain):
        if full is None:
            continue
        names = _defined_list(full)
        from collections import Counter

        count = Counter(names)
        dups = [
            n for n in dict.fromkeys(names) if count[n] > 1 or n in _PREDEFINED
        ]
        if dups:
            findings.append(
                build_finding(
                    Finding, "concept-defined-twice", {"concepts": dups},
                    {"file": label},
                )
            )
        else:
            from .concepts import definition_cycles

            cyc = definition_cycles(full)
            if cyc is not None:
                findings.append(
                    build_finding(
                        Finding, "circular-definitions",
                        {"count": cyc["count"], "cycles": cyc["cycles"]},
                        {"file": label}, None, {"defs": cyc["defs"]},
                    )
                )
        if own is None or _unmerged(ctx, res, key, set()):
            continue
        trees: list = []
        _import_defs(ctx, res, key, {key}, trees)
        trees.append(own)
        have = {n for t in trees for n in _defined_list(t)}
        needed: list[str] = []
        required: list[str] = []
        _required_of(ctx, res, key, {key}, required)
        for c in required:
            if c not in have and c not in needed:
                needed.append(c)
        if needed:
            findings.append(
                build_finding(
                    Finding, "required-concept-not-defined", {"concepts": needed},
                    {"file": label},
                )
            )


def _used(text, cvars=(), unique=True) -> list[str]:
    """UsedConcepts of a text: its non-predefined concept tokens, once each, in order."""
    from .concepts import _PREDEFINED, _TOKEN

    for cv in cvars:
        v = cv["value"]
        text = text.replace("{{ " + cv["name"] + " }}", v if isinstance(v, str) else str(v))
    return [
        c
        for c in (dict.fromkeys if unique else list)(m.group(0) for m in _TOKEN.finditer(text))
        if c not in _PREDEFINED
    ]


def _exports(res) -> set[str]:
    fm = res.frontmatter if res else None
    value = (fm or {}).get("exported_concepts")
    if isinstance(value, str) and value != "":
        value = [value]
    out: set[str] = set()
    for e in value if isinstance(value, list) else []:
        if isinstance(e, (str, dict)):
            lines = _entry_lines(e)
            if len(lines) == 1 and _ENTRY_LINE.fullmatch(lines[0]):
                out.add(lines[0][2:])
    return out


def _use_checks(ctx, chain, modules, reqs_of, findings) -> None:
    """received-use and undefined-concepts, per chain module."""
    from .concepts import _defined_list

    index = {key: i for i, (key, _l, _r, _t) in enumerate(chain)}
    excluded: dict[str, set[str]] = {}
    for f in findings:
        if f.name == "required-concept-not-defined":
            excluded.setdefault(f.about["file"], set()).update(f.fields["concepts"])
    skip: set[str] = set()
    for idx, (key, label, res, plain) in enumerate(chain):
        tree = modules[idx].get("tree")
        if plain is None or tree is None:
            continue
        if _unmerged(ctx, res, key, set()):
            skip.add(key)
            continue
        own_items = plain.get("definitions") or []
        received = [d for d in tree.get("definitions") or [] if d not in own_items]
        if not received:
            continue
        seen = set(_defined_list(tree))
        closure: list[int] = []
        stack = list(reversed(reqs_of.get(key, [])))
        visited = {key}
        while stack:
            loaded = ctx.load(stack.pop())
            if loaded is None or loaded[1] in visited:
                continue
            visited.add(loaded[1])
            if loaded[1] in index:
                closure.append(index[loaded[1]])
            stack.extend(reversed(reqs_of.get(loaded[1], [])))
        concepts: list[str] = []
        defs: list[str] = []
        homes: list[str] = []
        for item in received:
            for c in _used(item["markdown"], item.get("code_variables") or []):
                if c in seen or c in concepts:
                    continue
                homes_for = [i for i in sorted(closure) if c in _exports(chain[i][2])]
                if homes_for:
                    concepts.append(c)
                    defs.append(item["markdown"])
                    homes.append(modules[homes_for[0]]["name"])
        if concepts:
            findings.append(
                build_finding(
                    Finding,
                    "definition-from-requires-uses-concept-not-required",
                    {"concepts": concepts, "definitions": defs, "homes": homes},
                    {"file": label},
                )
            )
            excluded.setdefault(label, set()).update(concepts)

    found: dict[tuple, list] = {}
    for idx, (key, label, res, plain) in enumerate(chain):
        tree = modules[idx].get("tree")
        if tree is None or key in skip:
            continue
        known = set(_defined_list(tree))
        for section in ("definitions", "implementation reqs", "test reqs", "functional specs"):
            for item in tree.get(section) or []:
                occ: dict[str, int] = {}
                for c in _used(item["markdown"], item.get("code_variables") or [], False):
                    if c in known or c in excluded.get(label, ()):
                        continue
                    occ[c] = occ.get(c, 0) + 1
                    slot = found.setdefault((id(item), c, occ[c]), [item, section, c, []])
                    slot[3].append(modules[idx]["name"])
    for item, section, c, names in found.values():
        about = {"file": getattr(item, "file", None) or chain[0][1], "section": section}
        if section == "functional specs":
            about["func_id"] = item["id"]
        else:
            about["item"] = getattr(item, "number", None)
        findings.append(
            build_finding(
                Finding,
                "undefined-concept",
                {"concept": c, "markdown": item["markdown"], "chain_modules": names},
                about,
                getattr(item, "line", None),
            )
        )


_NOT_LOCATED = ("link-not-relative", "link-to-plain-file", "link-target-path-not-simplified")


def _locate(target, dirs):
    """('found', dir, real) | ('folder', real) | ('missing',) | ('outside', real)."""
    import os

    folder = None
    for d in dirs:
        p = os.path.join(d, target)
        if os.path.isfile(p):
            real = os.path.realpath(p)
            roots = [os.path.realpath(x) for x in dirs]
            if not any(real == r or real.startswith(r.rstrip(os.sep) + os.sep) for r in roots):
                return ("outside", real)
            return ("found", d)
        if folder is None and os.path.isdir(p):
            folder = os.path.realpath(p)
    if folder is not None:
        return ("folder", folder)
    return ("missing",)


def _locate_links(base, dirs, modules, findings):
    import os
    import re

    resources: dict[str, dict[str, str]] = {}
    done: set = set()

    def add(target, d):
        rel = os.path.relpath(os.path.join(d, target), base)
        resources.setdefault(target, {"path": rel.replace(os.sep, "/")})

    for m in modules or []:
        tree = m.get("tree") or {}
        for section, items in tree.items():
            for item in items:
                for oi, (target, line, about, faults) in enumerate(getattr(item, "occ", ())):
                    key = (oi, about.get("file"), line, target, tuple(sorted(about.items(), key=str)))
                    if key in done:
                        continue
                    done.add(key)
                    if any(f in _NOT_LOCATED for f in faults):
                        continue
                    res = _locate(target, dirs)
                    full = {"file": getattr(item, "file", None) or about.get("file"), **{k: v for k, v in about.items() if k != "file"}}
                    if res[0] == "found":
                        add(target, res[1])
                    elif res[0] == "missing":
                        findings.append(build_finding(
                            Finding, "link-target-not-found",
                            {"target": target, "directories": list(dirs)}, full, line,
                            parts={"directory_lines": "\n".join(
                                f"  {i}. {d}" for i, d in enumerate(dirs, 1))},
                        ))
                    else:
                        name = "link-target-is-folder" if res[0] == "folder" else "link-target-outside-project-folders"
                        findings.append(build_finding(
                            Finding, name, {"target": target, "path": res[1]}, full, line))
                if section == "functional specs":
                    for sk in ("conformance_tests", "acceptance_tests"):
                        for sc in item.get(sk) or []:
                            for lk in sc.get("linked_resources") or []:
                                t = lk["target"]
                                if (re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", t) or t.startswith(("/", "\\"))
                                        or t.endswith(".plain") or not t):
                                    continue
                                res = _locate(t, dirs)
                                if res[0] == "found":
                                    add(t, res[1])
    return resources
