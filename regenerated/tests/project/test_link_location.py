"""Conformance tests of the functionality link-location."""

IMPL = "implementation reqs"
FS = "functional specs"


def main(items, front="", entry=""):
    return (
        front
        + "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n"
        + "".join(f"- {item}\n" for item in items)
        + f"\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point{entry}.\n"
    )


def test_directory_does_not_hide_file(scenario):
    scenario.write_all(
        {
            "main.plain": main(["See [notes](notes)."]),
            "notes/readme.md": "Readme.\n",
            "templates/notes": "Notes.\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_result(
        result,
        {"modules": [{"name": "main"}], "test files": [], "resources": {"notes": {"path": "templates/notes"}}, "findings": []},
    )


def test_target_is_folder(scenario):
    scenario.write_all(
        {
            "main.plain": main(["See [docs](docs) and [here](.)."]),
            "docs/readme.md": "Readme.\n",
            "templates/docs/readme.md": "Readme.\n",
        }
    )
    result = scenario.project("main.plain")
    scenario.check_findings(
        result,
        [
            scenario.finding("link-target-is-folder", {"target": "docs", "path": scenario.real("docs")}, section=IMPL, item=2),
            scenario.finding("link-target-is-folder", {"target": ".", "path": scenario.real(".")}, section=IMPL, item=2),
        ],
    )


def test_target_outside_by_parent_segment(scenario):
    scenario.write_all(
        {"project/main.plain": main(["See [notes](../shared/notes.md)."]), "shared/notes.md": "Notes.\n"}
    )
    result = scenario.project("project/main.plain", dirs=["project"])
    scenario.check_findings(
        result,
        [
            scenario.finding(
                "link-target-outside-project-folders",
                {"target": "../shared/notes.md", "path": scenario.real("shared/notes.md")},
                section=IMPL,
                item=2,
            )
        ],
    )


def test_target_outside_by_symlink(scenario):
    scenario.write_all({"project/main.plain": main(["See [notes](notes.md)."]), "shared/notes.md": "Notes.\n"})
    scenario.symlink("project/notes.md", "shared/notes.md")
    result = scenario.project("project/main.plain", dirs=["project"])
    scenario.check_findings(
        result,
        [
            scenario.finding(
                "link-target-outside-project-folders",
                {"target": "notes.md", "path": scenario.real("shared/notes.md")},
                section=IMPL,
                item=2,
            )
        ],
    )


def test_parent_segment_from_template_dir_outside(scenario):
    scenario.write_all(
        {
            "app/main.plain": main(["See [notes](../notes.md)."]),
            "tpl/notes.md": "Notes.\n",
            "tpl/sub/readme.md": "Readme.\n",
        }
    )
    result = scenario.project("app/main.plain", dirs=["app", "tpl/sub"])
    scenario.check_findings(
        result,
        [
            scenario.finding(
                "link-target-outside-project-folders",
                {"target": "../notes.md", "path": scenario.real("tpl/notes.md")},
                section=IMPL,
                item=2,
            )
        ],
    )


def test_every_missing_link(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - lib/shared\nrequires:\n  - base\n---\n"
            "***implementation reqs***\n\n- :Implementation: is built from this module alone, see [gone](gone.md) and [gone](gone.md).\n\n"
            "***functional specs***\n\n# entry-point\n:Implementation: has an entry point, see [gone](gone.md).\n",
            "base.plain": "---\nimport:\n  - lib/shared\n---\n"
            "***implementation reqs***\n\n- :Implementation: follows the base rule, see [gone](gone.md).\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
            "lib/shared.plain": "***implementation reqs***\n\n- :Implementation: follows the shared rule, see [gone](gone.md).\n",
        }
    )
    result = scenario.project("main.plain")
    directories = scenario.dirs_given

    def missing(file, **where):
        return scenario.finding("link-target-not-found", {"target": "gone.md", "directories": directories}, file=file, **where)

    scenario.check_findings(
        result,
        [
            missing("main.plain", section=IMPL, item=1),
            missing("main.plain", section=IMPL, item=1),
            missing("main.plain", section=FS, func_id="entry-point"),
            missing("base.plain", section=IMPL, item=1),
            missing("lib/shared.plain", section=IMPL, item=1),
        ],
    )


def test_shape_fault_before_location(scenario):
    scenario.write("main.plain", main(["See [x](https://example.com/x.md) and [](gone.md)."]))
    result = scenario.project("main.plain", load=True)
    scenario.check_findings(
        result,
        [
            scenario.finding("link-not-relative", {"text": "x", "target": "https://example.com/x.md"}, section=IMPL, item=2),
            scenario.finding("link-text-empty-or-not-plain", {"target": "gone.md"}, section=IMPL, item=2),
            scenario.finding(
                "link-target-not-found",
                {"target": "gone.md", "directories": scenario.dirs_given},
                section=IMPL,
                item=2,
            ),
        ],
    )
