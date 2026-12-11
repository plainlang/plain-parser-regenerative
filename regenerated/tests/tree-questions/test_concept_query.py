"""Conformance tests of the functionality concept-query."""

IMPLEMENTATION = {"markdown": "- :Implementation: is built from this module alone."}
ENTRY = {"id": "entry-point", "markdown": ":Implementation: has an entry point."}


def test_undefined_in_first_use_order(questions):
    questions.ask(
        {"implementation reqs": [IMPLEMENTATION], "functional specs": [ENTRY]},
        [{"question": "undefined concepts", "text": "A :Shelf: holds a :Task: on a :Shelf: for :Implementation:."}],
        [[":Shelf:", ":Task:"]],
    )


def test_defined_concept_left_out(questions):
    questions.ask(
        {
            "definitions": [
                {"markdown": "- :Shelf: is a rack."},
                {"markdown": "- {{ c }} is a crate.", "code_variables": [{"name": "c", "value": ":Crate:"}]},
            ],
            "implementation reqs": [IMPLEMENTATION],
            "functional specs": [ENTRY],
        },
        [{"question": "undefined concepts", "text": "A :Shelf: holds a :Task: in a :Crate:."}],
        [[":Task:"]],
    )


def test_colon_after_digit_opens_no_token(questions):
    questions.ask(
        {"functional specs": [ENTRY]},
        [{"question": "undefined concepts", "text": "It meets at 10:30:00."}],
        [[]],
    )
