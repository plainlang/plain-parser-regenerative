"""Conformance tests of the functionality cycle-order."""

TAIL = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def test_eleven_cycles_show_ten(scenario):
    steps = [f"<Step{number}>" for number in range(1, 12)]
    scenario.write(
        "main.plain",
        "***definitions***\n\n"
        f"- <Hub> uses {', '.join(steps)}.\n\n"
        + "".join(f"- {step} returns to <Hub>.\n\n" for step in steps)
        + TAIL,
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding(
                "circular-definitions",
                {"count": 11, "cycles": [f"<Hub> -> <Step{number}> -> <Hub>" for number in range(1, 11)]},
            )
        ],
    )


def test_first_ten_of_many_cycles(scenario):
    scenario.write(
        "main.plain",
        "***definitions***\n\n"
        "- <Alpha> uses <Beta>, <Gamma>, <Delta>.\n\n"
        "- <Beta> uses <Alpha>, <Gamma>, <Delta>.\n\n"
        "- <Gamma> uses <Alpha>, <Beta>, <Delta>.\n\n"
        "- <Delta> uses <Alpha>, <Beta>, <Gamma>.\n\n" + TAIL,
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding(
                "circular-definitions",
                {
                    "count": 11,
                    "cycles": [
                        "<Alpha> -> <Beta> -> <Alpha>",
                        "<Alpha> -> <Gamma> -> <Alpha>",
                        "<Alpha> -> <Delta> -> <Alpha>",
                        "<Alpha> -> <Beta> -> <Gamma> -> <Alpha>",
                        "<Alpha> -> <Gamma> -> <Beta> -> <Alpha>",
                        "<Alpha> -> <Delta> -> <Beta> -> <Alpha>",
                        "<Alpha> -> <Delta> -> <Gamma> -> <Alpha>",
                        "<Alpha> -> <Beta> -> <Delta> -> <Gamma> -> <Alpha>",
                        "<Alpha> -> <Gamma> -> <Delta> -> <Beta> -> <Alpha>",
                        "<Alpha> -> <Delta> -> <Beta> -> <Gamma> -> <Alpha>",
                    ],
                },
            )
        ],
    )
