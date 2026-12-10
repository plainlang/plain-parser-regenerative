"""Conformance tests of the functionality resource-collection."""

TASK = ":Task:"


def link(text, target):
    return {"text": text, "target": target}


def tree_with_scenarios():
    return {
        "definitions": [
            {"markdown": f"- {TASK} is a unit, see `[resource]the notes`.", "linked_resources": [link("the notes", "notes.md")]}
        ],
        "implementation reqs": [
            {"markdown": "- Read `[resource]the zeta`.", "linked_resources": [link("the zeta", "zeta.md")]}
        ],
        "functional specs": [
            {
                "id": "alpha",
                "markdown": ":Implementation: does alpha with `[resource]the notes`.",
                "linked_resources": [link("the notes", "notes.md")],
                "conformance_tests": [
                    {"id": "alpha-runs", "text": "See `[resource]an aside`.", "linked_resources": [link("an aside", "aside.md")]},
                    {"id": "alpha-notes", "text": "See `[resource]the notes`.", "linked_resources": [link("the notes", "notes.md")]},
                ],
            },
            {
                "id": "beta",
                "markdown": ":Implementation: does beta with `[resource]the beta notes`.",
                "linked_resources": [link("the beta notes", "beta.md")],
                "conformance_tests": [
                    {"id": "beta-runs", "text": "See `[resource]the gamma`.", "linked_resources": [link("the gamma", "gamma.md")]}
                ],
            },
            {"id": "gamma", "markdown": ":Implementation: does gamma."},
        ],
    }


def entry(text, target, *sections):
    return {"text": text, "target": target, "sections": list(sections)}


def test_one_entry_per_file(questions):
    questions.ask(
        tree_with_scenarios(),
        [{"question": "links", "scenarios": True}],
        [
            [
                entry("an aside", "aside.md", "functional specs"),
                entry("the beta notes", "beta.md", "functional specs"),
                entry("the gamma", "gamma.md", "functional specs"),
                entry("the notes", "notes.md", "definitions", "functional specs", "functional specs"),
                entry("the zeta", "zeta.md", "implementation reqs"),
            ]
        ],
    )


def test_stops_at_func_id(questions):
    questions.ask(
        tree_with_scenarios(),
        [{"question": "links", "scenarios": True, "func_id": "alpha"}],
        [
            [
                entry("an aside", "aside.md", "functional specs"),
                entry("the notes", "notes.md", "definitions", "functional specs", "functional specs"),
                entry("the zeta", "zeta.md", "implementation reqs"),
            ]
        ],
    )


def test_scenarios_only_when_asked(questions):
    questions.ask(
        tree_with_scenarios(),
        [{"question": "links"}, {"question": "links", "sections": ["implementation reqs"]}],
        [
            [
                entry("the beta notes", "beta.md", "functional specs"),
                entry("the notes", "notes.md", "definitions", "functional specs"),
                entry("the zeta", "zeta.md", "implementation reqs"),
            ],
            [entry("the zeta", "zeta.md", "implementation reqs")],
        ],
    )


def test_scenarios_of_the_func_id_alone(questions):
    questions.ask(
        tree_with_scenarios(),
        [{"question": "links", "scenarios": True, "func_id": "beta"}],
        [
            [
                entry("the beta notes", "beta.md", "functional specs"),
                entry("the gamma", "gamma.md", "functional specs"),
                entry("the notes", "notes.md", "definitions", "functional specs"),
                entry("the zeta", "zeta.md", "implementation reqs"),
            ]
        ],
    )


def test_texts_in_code_point_order(questions):
    texts = ["b", "é", "B", "😀", "a", "Ａ"]
    questions.ask(
        {
            "implementation reqs": [
                {"markdown": f"- See `[resource]{text}`.", "linked_resources": [link(text, f"{number}.md")]}
                for number, text in enumerate(texts)
            ]
        },
        [{"question": "links"}],
        [
            [
                entry("B", "2.md", "implementation reqs"),
                entry("a", "4.md", "implementation reqs"),
                entry("b", "0.md", "implementation reqs"),
                entry("é", "1.md", "implementation reqs"),
                entry("Ａ", "5.md", "implementation reqs"),
                entry("😀", "3.md", "implementation reqs"),
            ]
        ],
    )


def test_target_under_second_text(questions):
    questions.ask(
        {
            "definitions": [
                {"markdown": f"- {TASK} is a unit, see `[resource]the notes`.", "linked_resources": [link("the notes", "notes.md")]}
            ],
            "functional specs": [
                {
                    "id": "alpha",
                    "markdown": ":Implementation: does alpha with `[resource]other notes`.",
                    "linked_resources": [link("other notes", "notes.md")],
                }
            ],
        },
        [{"question": "links"}],
        [{"error": {"name": "same-file-under-two-link-texts", "fields": {"text": "other notes", "target": "notes.md"}}}],
    )


def test_text_for_second_target(questions):
    questions.ask(
        {
            "definitions": [
                {"markdown": f"- {TASK} is a unit, see `[resource]the notes`.", "linked_resources": [link("the notes", "notes.md")]}
            ],
            "functional specs": [
                {
                    "id": "alpha",
                    "markdown": ":Implementation: does alpha with `[resource]the notes`.",
                    "linked_resources": [link("the notes", "alpha.md")],
                }
            ],
        },
        [{"question": "links"}],
        [{"error": {"name": "same-link-text-for-two-files", "fields": {"text": "the notes", "target": "alpha.md"}}}],
    )


def test_unknown_func_id(questions):
    questions.ask(
        {"functional specs": [{"id": "alpha", "markdown": ":Implementation: does alpha."}]},
        [{"question": "links", "func_id": "delta"}],
        [{"error": {"name": "func-id-not-found", "fields": {"func_id": "delta"}}}],
    )
