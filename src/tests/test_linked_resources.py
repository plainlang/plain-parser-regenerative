import pytest

from plain_parser import linked_resources, loaders


def record(tmp_path, markdown):
    return linked_resources.record_links(markdown, [str(tmp_path)], ValueError)


def test_link_in_a_code_span_is_text(tmp_path):
    markdown = "Write `[the notes](notes.md)` as a link."
    assert record(tmp_path, markdown) == (markdown, [])


def test_same_link_twice_is_recorded_once(tmp_path):
    (tmp_path / "a.md").write_text("a")
    markdown, links = record(tmp_path, "See [a](a.md) and [a](a.md).")
    assert markdown == "See `[resource]a` and `[resource]a`."
    assert links == [{"text": "a", "target": "a.md"}]


@pytest.mark.parametrize("target", ["http://x.org/a.md", "mailto:a@b.c", "//host/a.md", "/a.md", "a.plain", "no.md"])
def test_invalid_targets(tmp_path, target):
    with pytest.raises(ValueError):
        record(tmp_path, f"See [a]({target}).")


def test_base64_blob_limits():
    assert loaders.find_large_base64_blob("x " + "a" * 8191 + " y") is None
    blob = "aZ09+/-_" * 1024
    assert loaders.find_large_base64_blob("x " + blob + " y") == blob


def test_resolve_skips_a_directory(tmp_path):
    (tmp_path / "one" / "a.md").mkdir(parents=True)
    (tmp_path / "two").mkdir()
    (tmp_path / "two" / "a.md").write_text("a")
    dirs = [str(tmp_path / "one"), str(tmp_path / "two")]
    assert loaders.resolve_linked_resource(dirs, "a.md") == str(tmp_path / "two" / "a.md")
    assert loaders.resolve_linked_resource(dirs, "b.md") is None


def test_gif_is_an_unsupported_image(tmp_path):
    (tmp_path / "a.gif").write_bytes(b"GIF89a")
    with pytest.raises(loaders.UnsupportedImage):
        loaders.load_linked_resources([str(tmp_path)], [{"text": "a", "target": "a.gif"}], "app")
