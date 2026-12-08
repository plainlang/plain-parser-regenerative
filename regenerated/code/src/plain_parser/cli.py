"""Command line: `plain-parser parse|check <file>`."""

import argparse
import json
import os
import sys

import yaml

from . import Finding, read_project
from ._messages import build_finding, error_text


def _norm(path, base=None):
    return os.path.normpath(os.path.join(base or os.getcwd(), path))


class _Loader(yaml.SafeLoader):
    pass


def _mapping(loader, node, deep=False):
    seen = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=True)
        if key in seen:
            raise yaml.YAMLError(f"duplicate key {key!r}")
        seen.add(key)
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


_Loader.add_constructor("tag:yaml.org,2002:map", _mapping)


def _load_config(parser, args):
    name = args.config_name or "config.yaml"
    here = os.path.join(os.path.dirname(args.file) or ".", name)
    cwd = os.path.join(os.getcwd(), name)
    found = [p for p in (here, cwd) if os.path.exists(p)]
    if len(found) == 2 and os.path.realpath(here) != os.path.realpath(cwd):
        fields = {
            "config_name": name,
            "plain_file_directory": os.path.dirname(here),
            "working_directory": os.getcwd(),
        }
        parser.error(error_text("config-file-in-two-places", fields) + " [config-file-in-two-places]")
    if not found:
        return {}
    try:
        with open(found[0], encoding="utf-8") as h:
            data = yaml.load(h.read(), Loader=_Loader)
        if data is None:
            return {}
        if not isinstance(data, dict):
            raise ValueError("not a mapping")
    except (OSError, UnicodeDecodeError, yaml.YAMLError, ValueError) as e:
        msg = error_text("config-file-not-readable", {"error": str(e)})
        parser.error(msg + " [config-file-not-readable]")
    out = {}
    for key in ("template-dir", "tests-folder", "conformance-tests-script"):
        under, dash = data.get(key.replace("-", "_")), data.get(key)
        value = under if under not in (None, "") else dash
        if value in (None, "") or (value == [] and key == "tests-folder"):
            continue
        ok = isinstance(value, str)
        if key == "tests-folder" and isinstance(value, list):
            ok = all(isinstance(v, str) and v for v in value)
        if not ok:
            msg = error_text("config-file-not-readable", {"error": f"invalid value for {key}"})
            parser.error(msg + " [config-file-not-readable]")
        out[key] = value
    cdir = os.path.dirname(os.path.abspath(found[0]))
    if isinstance(out.get("template-dir"), str):
        shown = os.path.dirname(found[0]) if found[0] == here else "."
        out["shown-template-dir"] = os.path.join(shown or ".", out["template-dir"])
    for key in ("template-dir", "tests-folder"):
        v = out.get(key)
        if isinstance(v, str):
            out[key] = _norm(v, cdir)
        elif v:
            out[key] = [_norm(x, cdir) for x in v]
    return out


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="plain-parser")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("parse", "check"):
        p = sub.add_parser(name)
        p.add_argument("file")
        p.add_argument("--template-dir", default=None)
        p.add_argument("--tests-folder", action="append", default=[])
        p.add_argument("--config-name", default=None)
    return parser


def _read(parser, args, config, load_linked: bool):
    entry = _norm(args.file)
    dirs = [os.path.dirname(entry)]
    shown = [os.path.dirname(args.file) or "."]
    if args.template_dir:
        dirs.append(_norm(args.template_dir))
        shown.append(args.template_dir)
    elif config.get("template-dir"):
        dirs.append(str(config["template-dir"]))
        shown.append(config.get("shown-template-dir", str(config["template-dir"])))
    args.shown_dirs = shown
    args.real_dirs = list(dirs)
    folders = [f for f in args.tests_folder if f]
    if not folders and config.get("tests-folder"):
        tf = config["tests-folder"]
        folders = [tf] if isinstance(tf, str) else list(tf)
    else:
        folders = [_norm(f) for f in folders]
    if config.get("conformance-tests-script") and not folders:
        parser.error(error_text("conformance-script-without-tests-folder", {})
                     + " [conformance-script-without-tests-folder]")
    if entry.endswith(".plain") and not os.path.isfile(entry):
        f = build_finding(Finding, "module-not-found", {"module": args.file},
                          {"file": os.path.basename(entry)})
        from . import ProjectResult
        return ProjectResult(None, None, None, [f])
    need = bool(config.get("conformance-tests-script"))
    return read_project(entry, dirs, folders, need, load_linked)


def _clean(path):
    out = []
    for seg in path.split("/"):
        if seg == ".":
            continue
        if seg == "."*2 and out and out[-1] not in ("", "."*2):
            out.pop()
            continue
        out.append(seg)
    return "/".join(out) or "."


def _findings_text(args, findings):
    rows = []
    for f in findings:
        name = f.about.get("file", "")
        base = args.shown_dirs[0]
        for real, shown in zip(args.real_dirs, args.shown_dirs):
            if os.path.exists(os.path.join(real, name)):
                base = shown
                break
        rows.append((_clean(os.path.join(base, name)), f))
    rows.sort(key=lambda r: (r[0], r[1].line is not None, r[1].line or 0))
    out = []
    for file, f in rows:
        head = file + (f":{f.line}" if f.line is not None else "")
        out.append(f"{head}: " + f.message.replace("\n", "\n  ") + "\n")
    return "".join(out)


def _emit(text):
    try:
        sys.stdout.flush()
        sys.stdout.buffer.write(text.encode("utf-8"))
        sys.stdout.buffer.flush()
    except BrokenPipeError:
        try:
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        except (OSError, ValueError):
            pass


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    try:
        args = parser.parse_args(argv)
        config = _load_config(parser, args)
        _read_args = (parser, args, config)
        if config.get("conformance-tests-script") and not (
            [f for f in args.tests_folder if f] or config.get("tests-folder")
        ):
            parser.error(error_text("conformance-script-without-tests-folder", {})
                         + " [conformance-script-without-tests-folder]")
    except SystemExit as exit_:
        return exit_.code if isinstance(exit_.code, int) else 2
    if args.command == "check":
        result = _read(parser, args, config, True)
        if not result.findings:
            _emit(f"{args.file}: OK\n")
            return 0
        sys.stderr.write(_findings_text(args, result.findings))
        return 1
    result = _read(parser, args, config, False)
    if result.findings:
        doc = {
            "format_version": 3,
            "findings": [
                {
                    "name": f.name,
                    "fields": f.fields,
                    "about": f.about,
                    "message": f.message,
                    "line": f.line,
                }
                for f in result.findings
            ],
        }
        code = 1
    else:
        doc = {
            "format_version": 3,
            "modules": [
                {"module": m["name"], "tree": m.get("tree")}
                for m in result.modules or []
            ],
            "resources": {k: v["path"] for k, v in (result.resources or {}).items()},
            "test_plain_files": {
                t["name"]: {"module": t["module"], "func_id": t["func_id"]}
                for t in result.test_files or []
            },
        }
        code = 0
    _emit(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")
    return code
