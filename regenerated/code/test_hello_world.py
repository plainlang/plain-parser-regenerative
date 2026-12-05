import io
import unittest
from contextlib import redirect_stdout

import hello_world


class TestHelloWorld(unittest.TestCase):
    def test_displays_hello_world(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            hello_world.main()
        self.assertEqual(buf.getvalue(), "hello, world\n")


if __name__ == "__main__":
    unittest.main()
