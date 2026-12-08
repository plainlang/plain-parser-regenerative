from plain_parser.concepts import sort_definitions


def _tree(*texts):
    return {"definitions": [{"markdown": t} for t in texts]}


def test_spec_example():
    tree = _tree(
        "- :Order: uses :Item: and :Customer:.",
        "- :Item: uses :Product:.",
        "- :Customer: is a person.",
        "- :Product: is a thing.",
    )
    got = [e["markdown"].split(":")[1] for e in sort_definitions(tree)]
    assert got == ["Customer", "Product", "Item", "Order"]


def test_empty_and_cycle():
    assert sort_definitions({}) == []
    got = sort_definitions(_tree("- :A: uses :B:.", "- :B: uses :A:."))
    assert len(got) == 2
