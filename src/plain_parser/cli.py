"""The `plain-parser` command: check or parse a module file."""

import argparse
import json
import os
import sys
from importlib import metadata

import yaml

from plain_parser import loaders, plain_spec, project

FORMAT_VERSION = 2
DEFAULT_CONFIG_NAME = "config.yaml"
INTERRUPTED_EXIT_CODE = 130


def get_version() -> str:
    try:
        return metadata.version("plain-parser")
    except metadata.PackageNotFoundError:
        return "unknown"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="plain-parser", description="Check or parse a ***plain module file.")
    parser.add_argument("--version", action="version", version=f"plain-parser {get_version()}")
    commands = parser.add_subparsers(dest="command", metavar="{check,parse}", required=True)
    descriptions = {
        "check": "Check a module, its base chain, its test plain files and its linked files.",
        "parse": "Print the spec trees of a module and its base chain as JSON.",
    }
    for name, description in descriptions.items():
        command = commands.add_parser(name, help=description, description=description)
        command.add_argument("file", metavar="<file.plain>", help="the module file")
        command.add_argument("--template-dir", metavar="DIR", help="a second directory for modules and linked files")
        command.add_argument(
            "--tests-folder", metavar="DIR", action="append", help="a folder with test plain files (can be repeated)"
        )
        command.add_argument(
            "--config-name", metavar="NAME", default=DEFAULT_CONFIG_NAME, help="the name of the config file"
        )
    return parser


def read_config(parser: argparse.ArgumentParser, entry_directory: str, config_name: str) -> tuple[dict, str]:
    """The settings of the config file and its directory. Without a config file the settings are empty."""
    directories = [entry_directory]
    if os.path.realpath(os.getcwd()) != os.path.realpath(entry_directory):
        directories.append(os.getcwd())
    found = [directory for directory in directories if os.path.isfile(os.path.join(directory, config_name))]
    if not found:
        return {}, entry_directory
    if len(found) > 1:
        parser.error(
            f"the config file '{config_name}' is in two directories: {found[0]} and {found[1]}. Keep one of them."
        )
    path = os.path.join(found[0], config_name)
    try:
        with open(path, encoding="utf-8") as f:
            config = yaml.safe_load(f)
    except (yaml.YAMLError, UnicodeDecodeError, OSError) as error:
        parser.error(f"the config file '{path}' is not valid YAML: {error}")
    if config is None:
        config = {}
    if not isinstance(config, dict):
        parser.error(f"the config file '{path}' must hold keys with values.")
    return config, found[0]


def config_value(config: dict, key: str):
    """The value of a key, written with `-` or with `_`."""
    value = config.get(key)
    return value if value is not None else config.get(key.replace("-", "_"))


class Settings:
    """What one run of the command works with."""

    def __init__(self, parser: argparse.ArgumentParser, arguments: argparse.Namespace) -> None:
        self.entry_directory = os.path.dirname(os.path.abspath(arguments.file))
        self.module_file = os.path.basename(arguments.file)
        config, config_directory = read_config(parser, self.entry_directory, arguments.config_name)

        def from_config(path) -> str:
            return os.path.normpath(os.path.join(config_directory, os.path.expanduser(str(path))))

        template_dir = arguments.template_dir
        if template_dir is None and config_value(config, "template-dir"):
            template_dir = from_config(config_value(config, "template-dir"))
        self.template_dirs = [self.entry_directory] + ([template_dir] if template_dir else [])

        tests_folders = arguments.tests_folder
        if tests_folders is None:
            value = config_value(config, "tests-folder")
            folders = value if isinstance(value, list) else [value] if value else []
            tests_folders = [from_config(folder) for folder in folders]
        self.tests_folders = tests_folders

        self.require_test_plain_files = bool(config_value(config, "conformance-tests-script"))
        if self.require_test_plain_files and not self.tests_folders:
            parser.error(
                "the config file has a conformance tests script, so test plain files are required, but there is "
                "no tests folder. Give one with --tests-folder or with the config key `tests-folder`."
            )


def parse(settings: Settings) -> project.Project:
    return project.parse_project(
        settings.module_file, settings.template_dirs, settings.tests_folders, settings.require_test_plain_files
    )


def linked_resources_of(tree: dict) -> list[dict]:
    """Every linked resource of a tree: of its entries and of their scenarios."""
    resources: list[dict] = []
    for section in plain_spec.SECTIONS:
        for entry in tree.get(section) or []:
            resources.extend(entry.get("linked_resources") or [])
            for key in (plain_spec.CONFORMANCE_TESTS, plain_spec.ACCEPTANCE_TESTS):
                for scenario in entry.get(key) or []:
                    resources.extend(scenario.get("linked_resources") or [])
    return resources


def run_check(settings: Settings, file_as_given: str) -> int:
    try:
        parsed = parse(settings)
        for module_name, tree in parsed.chain:
            loaders.load_linked_resources(settings.template_dirs, linked_resources_of(tree), module_name)
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"{file_as_given}: OK")
    return 0


def print_json(document: dict) -> None:
    text = json.dumps(document, ensure_ascii=False, indent=2) + "\n"
    sys.stdout.flush()
    sys.stdout.buffer.write(text.encode("utf-8"))
    sys.stdout.buffer.flush()


def run_parse(settings: Settings) -> int:
    try:
        parsed = parse(settings)
        resources = {}
        for _, tree in parsed.chain:
            for resource in linked_resources_of(tree):
                path = loaders.resolve_linked_resource(settings.template_dirs, resource["target"])
                relative = os.path.relpath(os.path.abspath(path), settings.entry_directory)
                resources[resource["target"]] = relative.replace(os.sep, "/")
        document = {
            "format_version": FORMAT_VERSION,
            "modules": [{"module": module_name, "tree": tree} for module_name, tree in parsed.chain],
            "resources": resources,
            "test_plain_files": {
                entry.name: {"module": entry.parsed.module, "func_id": entry.parsed.func_id}
                for entry in parsed.test_plain_files
            },
        }
    except Exception as error:
        print_json({"format_version": FORMAT_VERSION, "type": type(error).__name__, "message": str(error)})
        return 1
    print_json(document)
    return 0


def main(argv: list[str] | None = None) -> int:
    """Run the command. Returns the exit code; a usage error and `--version` raise SystemExit."""
    parser = build_parser()
    arguments = parser.parse_args(argv)
    try:
        settings = Settings(parser, arguments)
        if arguments.command == "check":
            return run_check(settings, arguments.file)
        return run_parse(settings)
    except KeyboardInterrupt:
        return INTERRUPTED_EXIT_CODE


if __name__ == "__main__":
    sys.exit(main())
