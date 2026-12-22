"""The command line of plain-parser: the `parse` and `check` commands."""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass, field
from typing import Any, NoReturn

import yaml

from plain_parser._messages import make_finding
from plain_parser._project import read_project
from plain_parser._types import Finding, ProjectResult

__all__ = ["main"]

FORMAT_VERSION = 3


class _ConfigLoader(yaml.SafeLoader):
    """YAML where a key met twice in one mapping fails."""

    def construct_mapping(self, node: yaml.Node, deep: bool = False) -> dict[Any, Any]:
        if isinstance(node, yaml.MappingNode):
            self.flatten_mapping(node)
            seen: set[Any] = set()
            for key_node, _ in node.value:
                key = self.construct_object(key_node, deep=True)
                try:
                    if key in seen:
                        raise yaml.constructor.ConstructorError(
                            None, None, f"found a duplicate key {key!r}", key_node.start_mark
                        )
                    seen.add(key)
                except TypeError:
                    break
        return super().construct_mapping(node, deep=deep)


@dataclass
class Config:
    """What the config file gives: a template directory, the tests folders and the conformance tests script."""

    directory: str = ""  # the directory holding it, as the command writes it
    absolute_directory: str = ""
    template_dir: str | None = None
    tests_folders: list[str] = field(default_factory=list)
    script: str | None = None


class _ConfigError(Exception):
    pass


def _cancel(path: str) -> str:
    """The path with each `.` segment dropped and each `..` after a name cancelled with that name, as text."""
    segments: list[str] = []
    for segment in path.split("/"):
        if segment in ("", "."):
            continue
        if segment == ".." and segments and segments[-1] != "..":
            segments.pop()
        else:
            segments.append(segment)
    joined = "/".join(segments)
    return ("/" + joined) if path.startswith("/") else (joined or ".")


def _absolute(path: str) -> str:
    """The path joined to the working directory, its `.` and `..` segments cancelled in the text."""
    return _cancel(os.path.join(os.getcwd(), path).replace(os.sep, "/"))


def _read_value(mapping: dict[Any, Any], key: str) -> Any:
    """A key spelled with `_` or `-`: the `_` spelling unless its value counts as absent, else the `-` spelling."""
    for spelling in (key.replace("-", "_"), key):
        if spelling in mapping:
            value = mapping[spelling]
            if value is None or value == "":
                continue
            return value
    return None


def _read_config(path: str, directory: str, absolute_directory: str) -> Config:
    try:
        with open(path, "rb") as handle:
            text = handle.read().decode("utf-8")
    except UnicodeDecodeError:
        raise _ConfigError(f"{path}: the file is not UTF-8 text") from None
    except OSError as error:
        raise _ConfigError(f"{path}: {error.strerror or error}") from None
    try:
        loaded = yaml.load(text, Loader=_ConfigLoader)  # noqa: S506 - the loader is a SafeLoader
    except yaml.YAMLError as error:
        raise _ConfigError(f"{path}: {error}") from None
    if loaded is None:
        loaded = {}
    if not isinstance(loaded, dict):
        raise _ConfigError(f"{path}: expected a mapping of keys to values")

    config = Config(directory=directory, absolute_directory=absolute_directory)
    for key in ("template-dir", "conformance-tests-script"):
        value = _read_value(loaded, key)
        if value is not None and not isinstance(value, str):
            raise _ConfigError(f"{path}: `{key}` must be text")
        if key == "template-dir":
            config.template_dir = value
        else:
            config.script = value
    folders = _read_value(loaded, "tests-folder")
    if folders is not None:
        if isinstance(folders, str):
            config.tests_folders = [folders]
        elif isinstance(folders, list) and all(isinstance(each, str) and each != "" for each in folders):
            config.tests_folders = list(folders)
        else:
            raise _ConfigError(f"{path}: `tests-folder` must be text or a list of texts that are not empty")
    return config


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="plain-parser", description="Read plain specification modules.")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")
    for name, summary in (
        ("parse", "print the project of a module as JSON"),
        ("check", "check the project of a module and print its findings"),
    ):
        command = commands.add_parser(name, help=summary, allow_abbrev=False)
        command.add_argument("file", help="the entry module, a .plain file")
        command.add_argument("--template-dir", default=None, metavar="DIR")
        command.add_argument("--tests-folder", action="append", default=None, metavar="DIR")
        command.add_argument("--config-name", default="config.yaml", metavar="NAME")
    return parser


def _usage_error(parser: argparse.ArgumentParser, name: str, fields: dict[str, Any]) -> NoReturn:
    parser.error(f"{make_finding(name, fields, {}).message} [{name}]")


@dataclass
class Directories:
    """The template directories, as the project reads them and as the command writes them."""

    absolute: list[str] = field(default_factory=list)
    written: list[str] = field(default_factory=list)


def _write_stdout(data: bytes) -> None:
    """Write bytes to standard output, a closed reader leaving the exit code and standard error alone."""
    try:
        stream = getattr(sys.stdout, "buffer", None)
        if stream is not None:
            stream.write(data)
            stream.flush()
        else:
            sys.stdout.write(data.decode("utf-8"))
            sys.stdout.flush()
    except BrokenPipeError:
        try:
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        except (OSError, ValueError, AttributeError):
            pass


def _write_stderr(text: str) -> None:
    stream = getattr(sys.stderr, "buffer", None)
    try:
        if stream is not None:
            stream.write(text.encode("utf-8"))
            stream.flush()
        else:
            sys.stderr.write(text)
            sys.stderr.flush()
    except BrokenPipeError:
        pass


def _printed_file(finding: Finding, directories: Directories, entry_directory: str) -> str:
    """The file of a finding as it is printed: the first template directory holding a file at its path, joined with it."""
    file = str(finding.about.get("file", ""))
    base = entry_directory
    for absolute, written in zip(directories.absolute, directories.written):
        if os.path.isfile(os.path.join(absolute, file)):
            base = written
            break
    return _cancel(os.path.join(base, file).replace(os.sep, "/"))


def _document(result: ProjectResult) -> dict[str, Any]:
    if result.findings:
        return {
            "format_version": FORMAT_VERSION,
            "findings": [
                {"name": f.name, "fields": f.fields, "about": f.about, "message": f.message, "line": f.line}
                for f in result.findings
            ],
        }
    return {
        "format_version": FORMAT_VERSION,
        "modules": [{"module": module["name"], "tree": module["tree"]} for module in result.modules or []],
        "resources": {target: entry["path"] for target, entry in (result.resources or {}).items()},
        "test_plain_files": {
            file["name"]: {"module": file["module"], "func_id": file["func_id"]} for file in result.test_files or []
        },
    }


def _check_output(result: ProjectResult, args: argparse.Namespace, directories: Directories, entry_directory: str) -> int:
    if not result.findings:
        _write_stdout((args.file + ": OK\n").encode("utf-8"))
        return 0
    lines: list[tuple[str, int, int, str]] = []
    for finding in result.findings:
        printed = _printed_file(finding, directories, entry_directory)
        where = printed if finding.line is None else f"{printed}:{finding.line}"
        message = finding.message.replace("\n", "\n  ")
        lines.append((printed, 0 if finding.line is None else 1, finding.line or 0, f"{where}: {message}\n"))
    lines.sort(key=lambda each: (each[0], each[1], each[2]))
    _write_stderr("".join(each[3] for each in lines))
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    try:
        return _run(parser, parser.parse_args(argv))
    except SystemExit as stop:
        return stop.code if isinstance(stop.code, int) else (0 if stop.code is None else 2)


def _run(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    working = os.getcwd()
    entry_directory = os.path.dirname(args.file) or "."
    entry_absolute = _absolute(entry_directory)

    # the config file, in the directory of the file argument and then in the working directory
    config_name: str = args.config_name
    beside = _absolute(os.path.join(entry_directory, config_name))
    here = _absolute(config_name)
    found_beside, found_here = os.path.isfile(beside), os.path.isfile(here)
    if found_beside and found_here and beside != here:
        _usage_error(
            parser,
            "config-file-in-two-places",
            {"config_name": config_name, "plain_file_directory": entry_directory, "working_directory": working},
        )
    config = Config()
    if found_beside or found_here:
        config_path = beside if found_beside else here
        written_base = entry_directory if found_beside else "."
        written_directory = os.path.dirname(os.path.join(written_base, config_name)) or "."
        try:
            config = _read_config(config_path, written_directory, os.path.dirname(config_path))
        except _ConfigError as error:
            _usage_error(parser, "config-file-not-readable", {"error": str(error)})

    directories = Directories([entry_absolute], [entry_directory])
    if args.template_dir:
        directories.absolute.append(_absolute(args.template_dir))
        directories.written.append(args.template_dir)
    elif config.template_dir:
        directories.absolute.append(_cancel(os.path.join(config.absolute_directory, config.template_dir)))
        directories.written.append(os.path.join(config.directory, config.template_dir).replace(os.sep, "/"))

    given = [folder for folder in (args.tests_folder or []) if folder]
    if given:
        folders = [_absolute(folder) for folder in given]
    else:
        folders = [_cancel(os.path.join(config.absolute_directory, folder)) for folder in config.tests_folders]
    if config.script and not folders:
        _usage_error(parser, "conformance-script-without-tests-folder", {})

    entry = _absolute(args.file)
    if args.file.endswith(".plain") and os.path.basename(args.file) != ".plain" and not os.path.isfile(entry):
        result = ProjectResult(
            None, None, None, [make_finding("module-not-found", {"module": args.file}, {"file": os.path.basename(args.file)})]
        )
    else:
        result = read_project(entry, directories.absolute, folders, bool(config.script), args.command == "check")

    if args.command == "check":
        return _check_output(result, args, directories, entry_directory)
    document = json.dumps(_document(result), indent=2, ensure_ascii=False) + "\n"
    _write_stdout(document.encode("utf-8"))
    return 1 if result.findings else 0
