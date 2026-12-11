"""Conformance tests of the functionality specification-assembly."""


def test_specifications_up_to_func_id(questions):
    questions.ask(
        {
            "implementation reqs": [{"markdown": "- :Implementation: is built from this module alone."}],
            "test reqs": [{"markdown": "- :ConformanceTests: run the build."}],
            "functional specs": [
                {"id": "alpha", "markdown": ":Implementation: does alpha."},
                {
                    "id": "beta",
                    "markdown": ":Implementation: does beta.",
                    "conformance_tests": [{"id": "beta-runs", "text": "It does beta."}],
                    "acceptance_tests": [{"id": "beta-fails", "text": "It fails beta."}],
                },
                {"id": "gamma", "markdown": ":Implementation: does gamma."},
            ],
        },
        [{"question": "specifications", "func_id": "beta"}],
        [
            {
                "definitions": [],
                "implementation reqs": ["- :Implementation: is built from this module alone."],
                "test reqs": ["- :ConformanceTests: run the build."],
                "functional specs": [":Implementation: does alpha.", ":Implementation: does beta."],
                "conformance_tests": [{"id": "beta-runs", "text": "It does beta."}],
                "acceptance_tests": [{"id": "beta-fails", "text": "It fails beta."}],
                "code variables": None,
            }
        ],
    )


def test_code_variables_replaced(questions):
    tree = {
        "implementation reqs": [
            {"markdown": "- :Implementation: is built from this module alone."},
            {"markdown": "- The entry file is {{ main_file }}.", "code_variables": [{"name": "main_file", "value": "a.py"}]},
        ],
        "functional specs": [
            {"id": "entry-point", "markdown": ":Implementation: has an entry point."},
            {
                "id": "second",
                "markdown": ":Implementation: uses {{ main_file }} and {{ folder }}.",
                "code_variables": [{"name": "main_file", "value": "a.py"}, {"name": "folder", "value": "src"}],
                "conformance_tests": [
                    {
                        "id": "uses",
                        "text": "It uses {{ folder }}.",
                        "code_variables": [{"name": "folder", "value": "src"}],
                    }
                ],
            },
        ],
    }
    questions.ask(
        tree,
        [
            {"question": "specifications", "func_id": "second"},
            {"question": "specifications", "func_id": "second", "keep code variables": True},
        ],
        [
            {
                "definitions": [],
                "implementation reqs": ["- :Implementation: is built from this module alone.", "- The entry file is a.py."],
                "test reqs": [],
                "functional specs": [":Implementation: has an entry point.", ":Implementation: uses a.py and src."],
                "conformance_tests": [{"id": "uses", "text": "It uses src."}],
                "acceptance_tests": [],
                "code variables": {"main_file": "a.py", "folder": "src"},
            },
            {
                "definitions": [],
                "implementation reqs": [
                    "- :Implementation: is built from this module alone.",
                    "- The entry file is {{ main_file }}.",
                ],
                "test reqs": [],
                "functional specs": [
                    ":Implementation: has an entry point.",
                    ":Implementation: uses {{ main_file }} and {{ folder }}.",
                ],
                "conformance_tests": [{"id": "uses", "text": "It uses {{ folder }}."}],
                "acceptance_tests": [],
                "code variables": {"main_file": "a.py", "folder": "src"},
            },
        ],
    )


def test_code_variable_two_values(questions):
    questions.ask(
        {
            "implementation reqs": [
                {"markdown": "- The entry file is {{ main_file }}.", "code_variables": [{"name": "main_file", "value": "a.py"}]}
            ],
            "functional specs": [
                {"id": "entry-point", "markdown": ":Implementation: has an entry point."},
                {
                    "id": "second",
                    "markdown": ":Implementation: uses {{ main_file }}.",
                    "code_variables": [{"name": "main_file", "value": "b.py"}],
                },
            ],
        },
        [
            {"question": "specifications", "func_id": "second"},
            {"question": "specifications", "func_id": "entry-point"},
        ],
        [
            {
                "error": {
                    "name": "code-variable-with-two-values",
                    "fields": {"name": "main_file", "first_value": "a.py", "second_value": "b.py"},
                }
            },
            {
                "definitions": [],
                "implementation reqs": ["- The entry file is a.py."],
                "test reqs": [],
                "functional specs": [":Implementation: has an entry point."],
                "conformance_tests": [],
                "acceptance_tests": [],
                "code variables": {"main_file": "a.py"},
            },
        ],
    )


def test_scenario_value_differs(questions):
    questions.ask(
        {
            "implementation reqs": [
                {"markdown": "- The entry file is {{ main_file }}.", "code_variables": [{"name": "main_file", "value": "a.py"}]}
            ],
            "functional specs": [
                {
                    "id": "entry-point",
                    "markdown": ":Implementation: has an entry point.",
                    "conformance_tests": [
                        {
                            "id": "runs",
                            "text": "It runs {{ main_file }}.",
                            "code_variables": [{"name": "main_file", "value": "b.py"}],
                        }
                    ],
                }
            ],
        },
        [{"question": "specifications", "func_id": "entry-point"}],
        [
            {
                "error": {
                    "name": "code-variable-with-two-values",
                    "fields": {"name": "main_file", "first_value": "a.py", "second_value": "b.py"},
                }
            }
        ],
    )


def test_unknown_func_id(questions):
    questions.ask(
        {"functional specs": [{"id": "entry-point", "markdown": ":Implementation: has an entry point."}]},
        [{"question": "specifications", "func_id": "exit-point"}],
        [{"error": {"name": "func-id-not-found", "fields": {"func_id": "exit-point"}}}],
    )
