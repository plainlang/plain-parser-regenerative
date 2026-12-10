"""Conformance tests of the functionality functionality-walk."""

ABC = {
    "functional specs": [
        {"id": "alpha", "markdown": ":Implementation: does alpha."},
        {"id": "beta", "markdown": ":Implementation: does beta."},
        {"id": "gamma", "markdown": ":Implementation: does gamma."},
    ]
}
IDS = ["alpha", "beta", "gamma"]


def not_found(func_id):
    return {"error": {"name": "func-id-not-found", "fields": {"func_id": func_id}}}


def test_func_ids_in_module_order(questions):
    questions.ask(
        {
            "functional specs": [
                {"id": "zeta", "markdown": ":Implementation: does zeta."},
                {"id": "alpha", "markdown": ":Implementation: does alpha."},
                {"id": "mid", "markdown": ":Implementation: does mid."},
            ]
        },
        [
            {"question": "func-ids"},
            {"question": "first"},
            {"question": "is func-id", "text": "entry-point"},
            {"question": "is func-id", "text": "a--b"},
        ],
        [["zeta", "alpha", "mid"], "zeta", True, False],
    )


def test_no_first_without_functionalities(questions):
    questions.ask(
        {"implementation reqs": [{"markdown": "- :Implementation: is built from this module alone."}]},
        [{"question": "func-ids"}, {"question": "first"}],
        [[], None],
    )


def test_next_and_previous(questions):
    questions.ask(
        ABC,
        [
            {"question": "next", "func_id": "alpha"},
            {"question": "previous", "func_id": "beta"},
            {"question": "next", "func_id": "gamma"},
            {"question": "previous", "func_id": "alpha"},
        ],
        ["beta", "alpha", None, None],
    )


def test_ahead_of_a_func_id(questions):
    questions.ask(
        ABC,
        [{"question": "ahead", "func_id": "gamma"}, {"question": "ahead", "func_id": "alpha"}],
        [["alpha", "beta"], []],
    )


def test_range_with_and_without_end(questions):
    questions.ask(
        ABC,
        [
            {"question": "range", "start": "beta"},
            {"question": "range", "start": "beta", "end": "gamma"},
            {"question": "range", "start": "beta", "end": "beta"},
        ],
        [["beta", "gamma"], ["beta", "gamma"], ["beta"]],
    )


def test_unknown_func_id(questions):
    questions.ask(
        ABC,
        [
            {"question": "next", "func_id": "delta"},
            {"question": "previous", "func_id": "delta"},
            {"question": "ahead", "func_id": "delta"},
        ],
        [not_found("delta")] * 3,
    )


def test_range_unknown_start_and_end(questions):
    questions.ask(
        ABC,
        [{"question": "range", "start": "delta", "end": "omega"}],
        [{"error": {"name": "range-start-not-found", "fields": {"start": "delta", "func_ids": IDS}}}],
    )


def test_range_unknown_end(questions):
    questions.ask(
        ABC,
        [{"question": "range", "start": "alpha", "end": "delta"}],
        [{"error": {"name": "range-end-not-found", "fields": {"end": "delta", "func_ids": IDS}}}],
    )


def test_range_end_ahead_of_start(questions):
    questions.ask(
        ABC,
        [{"question": "range", "start": "gamma", "end": "alpha"}],
        [{"error": {"name": "range-start-after-end", "fields": {"start": "gamma", "end": "alpha"}}}],
    )
