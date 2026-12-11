"""Conformance tests of the functionality output-closed."""

import os
import subprocess
import sys

from conftest import RUN


def test_reader_gone_keeps_exit_code(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED)
    reader, writer = os.pipe()
    os.close(reader)
    try:
        done = subprocess.run(
            [sys.executable, "-c", RUN, "parse", "main.plain"],
            cwd=str(scenario.folder),
            env=scenario.environment(),
            stdout=writer,
            stderr=subprocess.PIPE,
        )
    finally:
        os.close(writer)
    assert done.returncode == 0
    assert done.stderr == b""
