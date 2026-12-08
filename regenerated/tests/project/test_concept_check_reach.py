# conformance tests of concepts:concept-check-reach
from plain_parser import read_project

FS = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
BASE_TAIL = (
    "***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
    "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n"
)


def run(tmp_path, files):
    for n, t in files.items():
        p = tmp_path / n
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(t)
    res = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)
    return sorted(
        ((f.name, f.fields, f.about) for f in res.findings), key=repr
    )


def srt(x):
    return sorted(x, key=repr)


# conformance scenario imported-item-undefined of concepts:concept-check-reach
def test_imported_item_undefined(tmp_path):
    got = run(tmp_path, {
        "main.plain": "---\nimport:\n  - parts/lib\nrequires:\n  - base\n---\n"
        "***definitions***\n\n- :Task: is a unit of work.\n\n"
        "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n" + FS,
        "base.plain": "---\nimport:\n  - parts/lib\n---\n" + BASE_TAIL,
        "parts/lib.plain": "***implementation reqs***\n\n- :Implementation: puts each :Task: in a :Lane:.\n",
    })
    md = "- :Implementation: puts each :Task: in a :Lane:."
    about = {"file": "parts/lib.plain", "section": "implementation reqs", "item": 1}
    exp = [
        ("undefined-concept", {"concept": ":Task:", "markdown": md, "chain_modules": ["base"]}, about),
        ("undefined-concept", {"concept": ":Lane:", "markdown": md, "chain_modules": ["base", "main"]}, about),
    ]
    assert got == srt(exp), (srt(exp), got)


# acceptance scenario unmergeable-import-hides of concepts:concept-check-reach
def test_unmergeable_import_hides(tmp_path):
    got = run(tmp_path, {
        "main.plain": "---\nimport:\n  - glossary\n  - lib\nrequires:\n  - base\n"
        'exported_concepts:\n  - ":Task:"\n---\n'
        "***functional specs***\n\n# entry-point\n:Implementation: handles each :Task:.\n",
        "base.plain": "---\nimport:\n  - lib\n---\n" + BASE_TAIL,
        "lib.plain": "***test reqs***\n\n- :ConformanceTests: check each :Lane:.\n",
    })
    exp = [
        ("module-not-found", {"module": "glossary"}, {"file": "main.plain"}),
        ("undefined-concept", {
            "concept": ":Lane:",
            "markdown": "- :ConformanceTests: check each :Lane:.",
            "chain_modules": ["base"],
        }, {"file": "lib.plain", "section": "test reqs", "item": 1}),
    ]
    assert got == srt(exp), (srt(exp), got)


# acceptance scenario requires-walk-fault-hides of concepts:concept-check-reach
def test_requires_walk_fault_hides(tmp_path):
    got = run(tmp_path, {
        "main.plain": "---\nrequires:\n  - mid\n  - side\n---\n"
        "***implementation reqs***\n\n- :Implementation: handles each :Task:.\n\n" + FS,
        "mid.plain": '---\nrequires:\n  - root\nexported_concepts:\n  - ":Task:"\n---\n'
        "***definitions***\n\n- :Task: is a unit of work.\n\n"
        "***implementation reqs***\n\n- :Implementation: follows the mid rule.\n\n"
        "***functional specs***\n\n# mid-step\n:Implementation: does the mid step.\n",
        "side.plain": "***implementation reqs***\n\n- :Implementation: handles each :Taks:.\n\n"
        "***functional specs***\n\n# side-step\n:Implementation: does the side step.\n",
        "root.plain": "***implementation reqs***\n\n- :Implementation: follows the root rule.\n\n"
        "# stray-heading\n:Implementation: is stray.\n",
    })
    exp = [
        ("heading-outside-functional-specs", {"raw": "stray-heading"},
         {"file": "root.plain", "section": "implementation reqs"}),
        ("text-outside-functional-specs", {"raw": ":Implementation: is stray."},
         {"file": "root.plain", "section": "implementation reqs"}),
        ("required-modules-not-in-one-line", {"module": "side"}, {"file": "main.plain"}),
    ]
    assert got == srt(exp), (srt(exp), got)
