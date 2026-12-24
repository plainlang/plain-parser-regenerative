#!/usr/bin/env python3
"""Check a parser's parse command against the corpus goldens.

    python3 run_corpus.py --cmd "plain-parser parse"
    PLAIN_PARSE_CMD="plain-parser parse" python3 run_corpus.py

For each case the command runs as `<cmd> <entry> [--template-dir <dir>]`, with absolute,
symlink-resolved paths, from a scratch working directory. Its stdout must be one JSON document.
The absolute input directory in an error message is replaced with <case_root>, then the document is
compared with the golden. One line is printed per failing case, then the total.

Exit codes: 0 every case passed, 1 a case failed, 2 usage error, 69 no cases found or the command
cannot be run. Standard library only, so a consumer runs it from a corpus checkout with nothing
installed. See FORMAT.md.
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

CASE_ROOT_PLACEHOLDER = "<case_root>"
SUCCESS_KEYS = ("format_version", "modules", "resources")
ERROR_KEYS = ("format_version", "type", "message", "message_prefix")


class CannotRun(Exception):
    """The parser command cannot be started."""


def load_cases(cases_dir: Path, name: Optional[str], tag: Optional[str]) -> List[Tuple[str, Path, Dict[str, Any]]]:
    """(name, case directory, meta) for every selected case under `cases_dir/<group>/<name>/`, sorted by name."""
    cases = []
    for meta_path in sorted(cases_dir.glob("*/*/meta.json")):
        case_dir = meta_path.parent
        case_name = f"{case_dir.parent.name}/{case_dir.name}"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if name is not None and case_name != name:
            continue
        if tag is not None and tag not in meta["tags"]:
            continue
        cases.append((case_name, case_dir, meta))
    return cases


class TimedOut(Exception):
    """The parser command did not finish in time."""


def run_parser(command: List[str], case_dir: Path, meta: Dict[str, Any], timeout: float) -> Tuple[Path, int, bytes]:
    """Run the command on the case; return the resolved input directory, the exit code and stdout."""
    input_dir = (case_dir / "input").resolve()
    args = [str(input_dir / meta["entry"])]
    if meta["template_dir"]:
        args += ["--template-dir", str(input_dir / meta["template_dir"])]
    with tempfile.TemporaryDirectory() as cwd:
        try:
            completed = subprocess.run([*command, *args], cwd=cwd, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            raise TimedOut(f"timed out after {timeout:g} s") from exc
        except OSError as exc:
            raise CannotRun(f"cannot run {shlex.join(command)}: {exc}") from exc
    return input_dir, completed.returncode, completed.stdout


def normalize(document: Dict[str, Any], input_dir: Path) -> Dict[str, Any]:
    """The document with the absolute input directory in `message` replaced with <case_root>."""
    if not isinstance(document.get("message"), str):
        return document
    return {**document, "message": document["message"].replace(str(input_dir), CASE_ROOT_PLACEHOLDER)}


def first_difference(actual: Dict[str, Any], golden: Dict[str, Any]) -> Optional[str]:
    """The first top-level key on which the document and the golden differ, or None."""
    is_success_golden = "modules" in golden
    keys = list(SUCCESS_KEYS if is_success_golden else ERROR_KEYS)
    keys += sorted((actual.keys() | golden.keys()) - set(keys))
    for key in keys:
        if key == "message_prefix" and key in golden:
            message = actual.get("message")
            if not (isinstance(message, str) and message.startswith(golden[key])):
                return "message"
        elif key == "message" and "message_prefix" in golden:
            continue
        elif actual.get(key, KeyError) != golden.get(key, KeyError):
            return key
    return None


def check_case(
    command: List[str], case_dir: Path, meta: Dict[str, Any], timeout: float = 60
) -> Tuple[Optional[str], Any, Any]:
    """The failure reason for one case (None when it passes), the actual document and the golden."""
    expected_path = case_dir / "expected.json"
    golden_path = expected_path if expected_path.is_file() else case_dir / "expected_error.json"
    golden = json.loads(golden_path.read_text(encoding="utf-8"))

    try:
        input_dir, exit_code, stdout = run_parser(command, case_dir, meta, timeout)
    except TimedOut as exc:
        return str(exc), None, golden
    if exit_code not in (0, 1):
        return f"exited with {exit_code}", None, golden
    try:
        document = json.loads(stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        document = None
    if not isinstance(document, dict):
        return f"stdout is not one JSON document (exit code {exit_code})", None, golden

    is_success = "modules" in document
    if exit_code != (0 if is_success else 1):
        kind = "a success" if is_success else "an error"
        return f"exited with {exit_code} but printed {kind} document", document, golden

    document = normalize(document, input_dir)
    key = first_difference(document, golden)
    return (f"{key} differs" if key else None), document, golden


def diff(actual: Any, golden: Any) -> str:
    def lines(obj: Any) -> List[str]:
        return json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False).splitlines(keepends=True)

    return "".join(difflib.unified_diff(lines(golden), lines(actual), "golden", "actual"))


def main(argv: Optional[List[str]] = None, default_cmd: Optional[str] = None) -> int:
    """Run the corpus. `default_cmd` is used when neither --cmd nor PLAIN_PARSE_CMD gives the command."""
    parser = argparse.ArgumentParser(prog="run_corpus.py", description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--cases", type=Path, default=Path(__file__).resolve().parent / "cases", help="The corpus cases/ directory."
    )
    parser.add_argument("--cmd", help="The parser's parse command. Default: $PLAIN_PARSE_CMD.")
    parser.add_argument("--case", help="Only this case, by name (<group>/<name>).")
    parser.add_argument("--tag", help="Only cases with this tag.")
    parser.add_argument("--timeout", type=float, default=60, help="Seconds a case may take. Default: 60.")
    parser.add_argument("-v", "--verbose", action="store_true", help="Print a diff for each failing case.")
    args = parser.parse_args(argv)

    command_text = args.cmd or os.environ.get("PLAIN_PARSE_CMD") or default_cmd
    if not command_text:
        parser.print_usage(sys.stderr)
        print("run_corpus.py: error: give the parse command with --cmd or PLAIN_PARSE_CMD", file=sys.stderr)
        return 2
    command = shlex.split(command_text)

    cases = load_cases(args.cases, args.case, args.tag)
    if not cases:
        print(f"run_corpus.py: no cases found under {args.cases}", file=sys.stderr)
        return 69

    failed = 0
    for name, case_dir, meta in cases:
        try:
            reason, actual, golden = check_case(command, case_dir, meta, args.timeout)
        except CannotRun as exc:
            print(f"run_corpus.py: {exc}", file=sys.stderr)
            return 69
        if reason is None:
            continue
        failed += 1
        print(f"FAIL {name}: {reason}")
        if args.verbose and actual is not None:
            print(diff(actual, golden), end="")

    print(f"{len(cases) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
