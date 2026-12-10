"""Conformance tests of the functionality parse-command."""

SUCCESS_KEYS = {"format_version", "modules", "resources", "test_plain_files"}


def test_success_document(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED)
    run = scenario.run("parse", "main.plain")
    assert (run.code, run.err) == (0, "")
    document = run.document()
    assert set(document) == SUCCESS_KEYS
    assert document["format_version"] == 3
    assert document["modules"] == [
        {
            "module": "main",
            "tree": {
                "implementation reqs": [{"markdown": "- :Implementation: is built from this module alone."}],
                "functional specs": [
                    {
                        "id": "entry-point",
                        "markdown": ":Implementation: has an entry point.",
                        "linked_resources": [],
                        "conformance_tests": [],
                        "acceptance_tests": [],
                    }
                ],
            },
        }
    ]
    assert document["resources"] == {} and document["test_plain_files"] == {}


def test_binary_file_beside_entry_not_read(scenario):
    scenario.write_all(
        {
            "main.plain": "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
            "- :Implementation: shows [the logo](logo.dat).\n\n"
            "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
            "logo.dat": bytes.fromhex("89504e47fffe0001"),
        }
    )
    run = scenario.run("parse", "main.plain")
    assert (run.code, run.err) == (0, "")
    document = run.document()
    assert set(document) == SUCCESS_KEYS and document["resources"] == {"logo.dat": "logo.dat"}


def test_error_document(scenario):
    scenario.write(
        "main.plain",
        "---\nrequires:\n  - base\n---\n" + scenario.WELL_FORMED,
    )
    run = scenario.run("parse", "main.plain")
    assert (run.code, run.err) == (1, "")
    document = run.document()
    assert set(document) == {"format_version", "findings"} and document["format_version"] == 3
    (finding,) = document["findings"]
    assert (finding["name"], finding["fields"]["module"], finding["about"]["file"]) == (
        "module-not-found",
        "base",
        "main.plain",
    )
