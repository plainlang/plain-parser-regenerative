# conformance tests of cli:check-command
# conformance tests of cli:output-encoding
# conformance tests of cli:output-closed
import json
import os
import subprocess
import sys

CODE = "import sys; from plain_parser.cli import main; sys.exit(main(sys.argv[1:]))"

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


def put(root, rel, text):
    f = root / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        f.write_bytes(text)
    else:
        f.write_text(text)


def run(cwd, *args, env=None, stdout=subprocess.PIPE):
    return subprocess.run(
        [sys.executable, "-c", CODE, *args], cwd=cwd, stdout=stdout,
        stderr=subprocess.PIPE, env=env,
    )


# conformance scenario every-finding-printed of cli:check-command
def test_every_finding_printed(tmp_path):
    put(tmp_path, "tpl/logo.dat", bytes.fromhex("89504E47FFFE0001"))
    put(tmp_path, "proj/main.plain", "---\nrequires:\n  - base\n---\n" + WF)
    put(tmp_path, "tpl/base.plain", """***implementation reqs***

- :Implementation: shows [the logo](logo.dat) and follows [the notes](gone.md).

***functional specs***

# base-step
:Implementation: does the base step.
""")
    p = run(tmp_path, "check", "proj/main.plain", "--template-dir", "tpl")
    assert p.returncode == 1, p
    assert p.stdout == b"", p.stdout
    err = p.stderr.decode()
    msg1 = (
        "Plain syntax error: Link gone.md does not exist. Linked resources are looked up "
        "relative to the following directories (highest to lowest precedence):\n"
        "    1. %s\n    2. %s" % (os.path.join(tmp_path, "proj"), os.path.join(tmp_path, "tpl"))
    )
    msg2 = (
        "Referenced resource 'logo.dat' is a binary file. Only text files "
        "(e.g. .md, .txt, .json, .yaml) can be referenced from a .plain file."
    )
    import re
    lines = [re.sub(r"^(tpl/[a-z.]+):\d+: ", r"\1: ", l) for l in err.split("\n")]
    i1 = [i for i, l in enumerate(lines) if l.startswith("tpl/base.plain: ")]
    i2 = [i for i, l in enumerate(lines) if l.startswith("tpl/logo.dat: ")]
    assert len(i1) == 1 and len(i2) == 1 and i1[0] < i2[0], err
    first = "\n".join(lines[i1[0]:i2[0]])
    assert first == "tpl/base.plain: " + msg1, (first, err)
    assert "\n".join(lines[i2[0]:]).rstrip("\n") == "tpl/logo.dat: " + msg2, err


# conformance scenario check-prints-line of cli:check-command
def test_check_prints_line(tmp_path):
    put(tmp_path, "main.plain", """***definitions***

- :Task: is a unit of work.

- :Task: is a job.

***implementation reqs***

- :Implementation: is built.
  - It follows [the notes](gone.md).
- It uses :Ghost:.

***functional specs***

# entry-point
:Implementation: has an entry point.
""")
    p = run(tmp_path, "check", "main.plain")
    assert p.returncode == 1, p
    assert p.stdout == b""
    lines = p.stderr.decode().split("\n")
    heads = [l for l in lines if l.startswith("main.plain")]
    assert len(heads) == 3, lines
    assert heads[0].startswith("main.plain: ") and "Task" in heads[0], heads
    assert heads[1].startswith("main.plain:10: ") and "gone.md" in heads[1], heads
    assert heads[2].startswith("main.plain:11: ") and ":Ghost:" in heads[2], heads
    assert "defined multiple times" in heads[0]
    assert "does not exist" in heads[1]
    assert "is not defined" in heads[2]


# conformance scenario ascii-standard-output of cli:output-encoding
def test_ascii_standard_output(tmp_path):
    put(tmp_path, "main.plain", WF.replace("entry point.", "entry point, café."))
    env = dict(os.environ, PYTHONIOENCODING="ascii")
    env.pop("PYTHONUTF8", None)
    p = run(tmp_path, "parse", "main.plain", env=env)
    assert p.returncode == 0, p
    doc = json.loads(p.stdout.decode("utf-8"))
    text = doc["modules"][0]["tree"]["functional specs"][0]["markdown"]
    assert "café" in text, doc


# conformance scenario reader-gone-keeps-exit-code of cli:output-closed
def test_reader_gone_keeps_exit_code(tmp_path):
    put(tmp_path, "main.plain", WF)
    r, w = os.pipe()
    os.close(r)
    try:
        p = run(tmp_path, "parse", "main.plain", stdout=w)
    finally:
        os.close(w)
    assert p.returncode == 0, p
    assert p.stderr == b"", p.stderr
