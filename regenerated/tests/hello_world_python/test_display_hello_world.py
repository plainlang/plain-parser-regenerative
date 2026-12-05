# conformance tests of hello_world_python:display-hello-world
import os
import subprocess
import sys
import time
import unittest


class DisplayHelloWorldTests(unittest.TestCase):
    # conformance scenario prints-hello-world of hello_world_python:display-hello-world
    def test_prints_hello_world(self):
        start = time.monotonic()
        result = subprocess.run(
            [sys.executable, "hello_world.py"],
            cwd=os.getcwd(),
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
        )
        elapsed = time.monotonic() - start
        self.assertEqual(
            result.stdout.strip(),
            "Hello, Saturn",
            f"expected stdout 'Hello, Saturn', got {result.stdout!r}; stderr={result.stderr!r}",
        )
        self.assertEqual(
            result.returncode,
            0,
            f"expected exit code 0, got {result.returncode}; stderr={result.stderr!r}",
        )
        self.assertLess(elapsed, 1.0, f"expected under 1 second, took {elapsed:.3f}s")
