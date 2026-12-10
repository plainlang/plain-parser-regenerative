"""Conformance tests of the functionality resource-loading."""

import builtins
import os

FS = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def main(*targets):
    seen = ", ".join(f"see [{target.split('.')[0]}]({target})" for target in targets)
    return f"***implementation reqs***\n\n- :Implementation: is built from this module alone, {seen}.\n\n" + FS


def test_utf8_file_loads(scenario):
    scenario.write_all({"main.plain": main("notes.md"), "notes.md": "Café notes.\n"})
    result = scenario.project("main.plain", tests=["tests"], load=True)
    scenario.check_result(
        result,
        {
            "modules": [{"name": "main"}],
            "test files": [],
            "resources": {"notes.md": {"path": "notes.md", "text": "Café notes.\n"}},
            "findings": [],
        },
    )


def test_prefixed_run_below_limit_loads(scenario):
    scenario.write_all(
        {"main.plain": main("small.md"), "small.md": "data:image/png;base64," + "A" * 8180}
    )
    result = scenario.project("main.plain", tests=["tests"], load=True)
    scenario.check_result(
        result,
        {"modules": [{"name": "main"}], "test files": [], "resources": {"small.md": {"path": "small.md"}}, "findings": []},
    )
    assert result.resources["small.md"]["text"].startswith("data:image/png;base64,")


def test_loading_off_skips_bad_file(scenario):
    scenario.write_all({"main.plain": main("notes.md"), "notes.md": "Caf\xe9 notes.".encode("latin-1")})
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_result(
        result,
        {"modules": [{"name": "main"}], "test files": [], "resources": {"notes.md": {"path": "notes.md"}}, "findings": []},
    )
    assert result.resources["notes.md"] == {"path": "notes.md"}


def test_blob_length_counts_prefix_and_padding(scenario):
    scenario.write_all(
        {"main.plain": main("logo.md"), "logo.md": "data:image/png;base64," + "A" * 8192 + "== " + "B" * 9000}
    )
    result = scenario.project("main.plain", load=True)
    scenario.check_findings(
        result,
        [
            scenario.finding("base64-data-in-linked-file", {"target": "logo.md", "length": 8216}, file="logo.md"),
            scenario.finding("base64-data-in-linked-file", {"target": "logo.md", "length": 9000}, file="logo.md"),
        ],
    )


def test_file_gone_when_read(scenario, monkeypatch):
    scenario.write_all({"main.plain": main("notes.md"), "notes.md": "Notes.\n"})
    real_open = builtins.open

    def open_after_deleting(file, *args, **kwargs):
        if os.path.basename(str(file)) == "notes.md":
            os.remove(file)
        return real_open(file, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", open_after_deleting)
    result = scenario.project("main.plain", load=True)
    monkeypatch.undo()
    scenario.check_findings(result, [scenario.finding("linked-file-no-longer-there", {"target": "notes.md"}, file="notes.md")])


def test_placed_in_linked_file(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - base\n---\n" + main("cafe.md"),
            "base.plain": "***implementation reqs***\n\n- :Implementation: follows the base rule, see [cafe](cafe.md).\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
            "cafe.md": "Caf\xe9 notes.".encode("latin-1"),
        }
    )
    result = scenario.project("main.plain", load=True)
    scenario.check_findings(result, [scenario.finding("linked-file-not-text", {"target": "cafe.md"}, file="cafe.md")])


def test_every_bad_file(scenario):
    scenario.write_all(
        {
            "main.plain": "***implementation reqs***\n\n- :Implementation: is built from this module alone, see [zeta](a.md) and [alpha](b.md).\n"
            "- See [notes](c.md) and [notes](d.md).\n\n" + FS,
            "a.md": "Caf\xe9 notes.".encode("latin-1"),
            "b.md": "A" * 8192,
            "c.md": "C.\n",
            "d.md": "D.\n",
        }
    )
    result = scenario.project("main.plain", load=True)
    scenario.check_findings(
        result,
        [
            scenario.finding("linked-file-not-text", {"target": "a.md"}, file="a.md"),
            scenario.finding("base64-data-in-linked-file", {"target": "b.md", "length": 8192}, file="b.md"),
            scenario.finding("same-link-text-for-two-files", {"text": "notes", "target": "c.md"}),
            scenario.finding("same-link-text-for-two-files", {"text": "notes", "target": "d.md"}),
        ],
    )


def test_link_in_file_imported_without_tree(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - common\n---\n"
            "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\nStray paragraph.\n\n" + FS,
            "common.plain": "***implementation reqs***\n\n- :Implementation: follows the common rule, see [notes](notes.md).\n"
            "- :Implementation: keeps [the data](data.md) beside it.\n",
            "data.md": "A" * 8192,
        }
    )
    result = scenario.project("main.plain", load=True)
    scenario.check_findings(
        result,
        [
            scenario.finding("text-outside-functional-specs", {"raw": "Stray paragraph."}, section="implementation reqs"),
            scenario.finding(
                "link-target-not-found",
                {"target": "notes.md", "directories": scenario.dirs_given},
                file="common.plain",
                section="implementation reqs",
                item=1,
            ),
            scenario.finding("base64-data-in-linked-file", {"target": "data.md", "length": 8192}, file="data.md"),
        ],
    )
