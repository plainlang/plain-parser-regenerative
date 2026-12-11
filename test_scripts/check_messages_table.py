#!/usr/bin/env python3
"""The message table of a build against the topic files of resources/errors.

Usage: check_messages_table.py <build_folder> [--errors DIR]

Run by run_unittests_python.sh with the build's own interpreter, once the unit tests pass. The
stack module asks for one table, MESSAGES of plain_parser._messages, from error name to message,
and for no message text anywhere else in the package. This script checks both, with no model in
the loop:

1. Every key of MESSAGES is an error name of a topic file, and its value is that entry's message,
   character for character, placeholders included. A name the build does not raise yet may be
   absent, since the table grows module by module.
2. No other module of the package holds a stretch of a message: each run of 24 or more characters
   between two placeholders of a catalogue message is searched in every string of every other
   module.

A problem is printed with the error's name, the text expected as a Python string to copy, the text
found, and the file and line. At most 15 problems of each kind are printed, with the count of the
rest, so the output stays short. Exit code 0 when there is none, 1 otherwise.
"""

import argparse
import ast
import importlib
import re
import sys
from pathlib import Path

import yaml

PLACEHOLDER = re.compile(r"\{[a-z_]+\}")
SHORTEST_STRETCH = 24
MOST_SHOWN = 15


def catalogue_messages(errors_dir: Path) -> dict[str, str]:
    messages: dict[str, str] = {}
    for path in sorted(errors_dir.glob("*.yaml")):
        for name, entry in (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).items():
            messages[name] = entry["message"]
    return messages


def table_problems(catalogue: dict[str, str]) -> list[str]:
    try:
        table = importlib.import_module("plain_parser._messages").MESSAGES
    except Exception as error:  # the import itself is what is being checked
        return [
            "plain_parser._messages has no MESSAGES table "
            f"({type(error).__name__}: {error}). The package holds one dictionary MESSAGES in "
            "src/plain_parser/_messages.py, from each error name it raises to the message of that "
            "error's entry in the linked topic file."
        ]
    if not isinstance(table, dict):
        return [f"MESSAGES of plain_parser._messages is a {type(table).__name__}, not a dictionary from error name to message."]
    problems = []
    for name, text in table.items():
        if name not in catalogue:
            problems.append(f"MESSAGES has the key {name!r}, which is no error name of the topic files.")
        elif text != catalogue[name]:
            problems.append(
                f"MESSAGES[{name!r}] is not the message of its entry. Copy the expected text as it stands.\n"
                f"    expected: {catalogue[name]!r}\n"
                f"    found:    {text!r}"
            )
    return problems


def stray_text_problems(package: Path, catalogue: dict[str, str]) -> list[str]:
    stretches: dict[str, str] = {}
    for name, message in catalogue.items():
        for stretch in PLACEHOLDER.split(message):
            if len(stretch) >= SHORTEST_STRETCH:
                stretches.setdefault(stretch, name)
    problems = []
    for path in sorted(package.rglob("*.py")):
        if path.name == "_messages.py":
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:
            continue  # the unit tests report a module that does not parse
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
                continue
            for stretch, name in stretches.items():
                if stretch in node.value:
                    problems.append(f"{path.relative_to(package.parent.parent)}:{node.lineno} holds text of the message of {name!r}: {stretch!r}")
                    break
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("build", type=Path)
    parser.add_argument("--errors", type=Path, default=Path(__file__).resolve().parent.parent / "resources" / "errors")
    args = parser.parse_args(argv)

    catalogue = catalogue_messages(args.errors)
    package = args.build / "src" / "plain_parser"
    table, stray = table_problems(catalogue), stray_text_problems(package, catalogue)
    if table or stray:
        print(f"FAIL: the message table, {len(table) + len(stray)} problem(s)")
        for problems in (table, stray):
            for problem in problems[:MOST_SHOWN]:
                print(f"- {problem}")
            if len(problems) > MOST_SHOWN:
                print(f"- and {len(problems) - MOST_SHOWN} more of this kind")
        if stray:
            print(
                "Message text lives in MESSAGES of src/plain_parser/_messages.py alone. Build each of these errors "
                "through the function of _messages, from its name and its fields."
            )
        return 1
    print(f"PASS: the message table agrees with the topic files ({len(catalogue)} error names) and no other module holds message text.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
