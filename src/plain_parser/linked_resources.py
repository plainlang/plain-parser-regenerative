"""Links to files in the markdown of a specification."""

import os
import re

import mistletoe
from mistletoe import span_token

from plain_parser.exceptions import PlainSyntaxError
from plain_parser.loaders import resolve_linked_resource

PLAIN_EXTENSION = ".plain"
_LINK_PATTERN = re.compile(r"(!?)\[([^\[\]]*)\]\(\s*<?([^()\s<>]*)>?(?:\s+\"[^\"]*\")?\s*\)")
_URL_PATTERN = re.compile(r"^(?:[A-Za-z][A-Za-z0-9+.\-]*:|//)")


def _link_targets(markdown: str) -> tuple[set[str], set[str]]:
    """The targets of the links and of the inline images that the markdown holds."""
    links: set[str] = set()
    images: set[str] = set()

    def walk(token) -> None:
        if isinstance(token, span_token.Image):
            images.add(token.src)
        elif isinstance(token, span_token.Link):
            links.add(token.target)
        for child in getattr(token, "children", None) or ():
            walk(child)

    walk(mistletoe.Document(markdown.split("\n")))
    return links, images


def find_links(markdown: str, template_dirs: list[str], error) -> list[tuple[re.Match, dict]]:
    """The valid links of a markdown text, in order. `error` makes the exception for an invalid link."""
    if "](" not in markdown:
        return []
    links, images = _link_targets(markdown)
    found = []
    for match in _LINK_PATTERN.finditer(markdown):
        is_image, text, target = match.group(1) == "!", match.group(2), match.group(3)
        if is_image and target in images:
            raise error(
                f"Inline image `{match.group(0)}` is not supported. Link the image as a file: `[{text}]({target})`."
            )
        if target not in links:
            continue
        check_target(text, target, template_dirs, error)
        found.append((match, {"text": text, "target": target}))
    return found


def check_target(text: str, target: str, template_dirs: list[str], error) -> None:
    if not text.strip():
        raise error(f"The link to `{target}` has no text.")
    if _URL_PATTERN.match(target):
        raise error(f"The link target `{target}` is a URL. Only links to files are supported.")
    if target.startswith(("/", "\\")) or os.path.isabs(target):
        raise error(f"The link target `{target}` is an absolute path. Give a path relative to the module.")
    if target.lower().endswith(PLAIN_EXTENSION):
        raise error(f"The link target `{target}` is a plain file. A plain file cannot be a linked resource.")
    if resolve_linked_resource(template_dirs, target) is None:
        raise error(f"The linked file `{target}` was not found as a file in: {', '.join(template_dirs)}.")


def record_links(markdown: str, template_dirs: list[str], error) -> tuple[str, list[dict]]:
    """Put `[resource]<text>` in backticks in place of each link. Returns the markdown and the links."""
    found = find_links(markdown, template_dirs, error)
    linked_resources: list[dict] = []
    for _, link in found:
        if link not in linked_resources:
            linked_resources.append(link)
    for match, link in reversed(found):
        markdown = markdown[: match.start()] + f"`[resource]{link['text']}`" + markdown[match.end() :]
    return markdown, linked_resources
