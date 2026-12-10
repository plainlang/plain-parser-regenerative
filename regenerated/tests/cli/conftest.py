"""Support for the conformance tests of the cli module: the files of a scenario and the runs of the command line."""

import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import plain_parser
import pytest

WELL_FORMED = (
    "***implementation reqs***\n"
    "\n"
    "- :Implementation: is built from this module alone.\n"
    "\n"
    "***functional specs***\n"
    "\n"
    "# entry-point\n"
    ":Implementation: has an entry point.\n"
)
TEST_FILE = (
    "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n# runs\nIt runs.\n\n***acceptance tests***\n"
)
RUN = "import sys\nfrom plain_parser.cli import main\nsys.exit(main())\n"


def concepts(text):
    """A name in angle brackets that starts with a capital letter stands for that name between colons."""
    return re.sub(r"<([A-Z][^<>\n]*)>", r":\1:", text)


@dataclass
class Run:
    code: int
    out: bytes
    err: str

    def document(self):
        """The JSON document the command printed on standard output."""
        return json.loads(self.out.decode("utf-8"))

    def names(self):
        return [module["module"] for module in self.document()["modules"]]


class Scenario:
    WELL_FORMED = WELL_FORMED
    TEST_FILE = TEST_FILE

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def write(self, path, content):
        """Write a file a scenario shows; a name in angle brackets that starts with a capital letter is read first."""
        target = self.folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, str):
            content = concepts(content).encode("utf-8")
        target.write_bytes(content)

    def write_all(self, files):
        for path, content in files.items():
            self.write(path, content)

    def environment(self, **extra):
        env = dict(os.environ)
        package_parent = os.path.dirname(os.path.dirname(plain_parser.__file__))
        env["PYTHONPATH"] = package_parent + os.pathsep + env.get("PYTHONPATH", "")
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env.update(extra)
        return env

    def run(self, *args, cwd=None, **extra_env):
        """Run `plain-parser` with the arguments in the folder holding the scenario's files, or in `cwd` there."""
        folder = self.folder / cwd if cwd else self.folder
        folder.mkdir(parents=True, exist_ok=True)
        done = subprocess.run(
            [sys.executable, "-c", RUN, *args],
            cwd=str(folder),
            env=self.environment(**extra_env),
            capture_output=True,
        )
        return Run(done.returncode, done.stdout, done.stderr.decode("utf-8"))

    def findings(self, run, lines=False):
        """The findings printed on standard error, each with its `:<line>` left out unless `lines`."""
        found = []
        for line in run.err.splitlines():
            if line.startswith("  ") and found:
                found[-1] += "\n" + line
            elif line:
                found.append(line)
        if not lines:
            found = [re.sub(r"^([^\s:]+):\d+: ", r"\1: ", each) for each in found]
        return found

    def usage_error(self, run, naming):
        assert run.code == 2
        assert run.out == b""
        assert naming in run.err


@pytest.fixture
def scenario(tmp_path: Path) -> Scenario:
    return Scenario(tmp_path)
