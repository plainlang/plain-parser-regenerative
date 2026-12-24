"""Linked files: where they are, and their content."""

import os
import re
from dataclasses import dataclass

from plain_parser.exceptions import UnsupportedBase64Content, UnsupportedImage, UnsupportedResourceType

MAX_BASE64_BLOB_LENGTH = 8192
MAX_IMAGE_SIZE = 3670016  # 3.5 MiB

_BASE64_BLOB_PATTERN = re.compile(r"[A-Za-z0-9+/\-_]{%d,}" % MAX_BASE64_BLOB_LENGTH)

# extension -> (MIME type, signature)
_IMAGE_TYPES = {
    ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
    ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
}
_UNSUPPORTED_IMAGE_EXTENSIONS = {".svg", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".ico", ".heic", ".avif"}


@dataclass
class LinkedImage:
    mime_type: str
    data: bytes


def find_large_base64_blob(text: str) -> str | None:
    """The first run of base64 characters that is too long for a specification, or None."""
    match = _BASE64_BLOB_PATTERN.search(text)
    return match.group(0) if match else None


def check_no_base64_blob(text: str, place: str) -> None:
    blob = find_large_base64_blob(text)
    if blob is not None:
        raise UnsupportedBase64Content(
            f"Unsupported base64 content in {place}: a run of {len(blob)} base64 characters starts with "
            f"'{blob[:40]}...'. Runs of {MAX_BASE64_BLOB_LENGTH} or more characters are not supported. "
            "Put the content in a file and link the file."
        )


def resolve_linked_resource(dirs: list[str], file_name: str) -> str | None:
    """The path of the file in the first directory that holds it as a file. A directory of that name is skipped."""
    for directory in dirs:
        path = os.path.join(directory, file_name)
        if os.path.isfile(path):
            return path
    return None


def _load_image(path: str, target: str, extension: str) -> LinkedImage:
    mime_type, signature = _IMAGE_TYPES[extension]
    size = os.path.getsize(path)
    if size > MAX_IMAGE_SIZE:
        raise UnsupportedImage(
            f"Unsupported image '{target}': its size is {size} bytes, and the largest supported image "
            f"is {MAX_IMAGE_SIZE} bytes (3.5 MiB)."
        )
    with open(path, "rb") as f:
        data = f.read()
    if not data.startswith(signature):
        raise UnsupportedImage(f"Unsupported image '{target}': its content is not a valid {mime_type} image.")
    return LinkedImage(mime_type=mime_type, data=data)


def load_linked_resource(template_dirs: list[str], target: str, module_name: str) -> str | LinkedImage:
    """The content of one linked file: text, or an image."""
    path = resolve_linked_resource(template_dirs, target)
    if path is None:
        raise FileNotFoundError(
            f"Linked file '{target}' of module '{module_name}' was not found in: {', '.join(template_dirs)}."
        )
    extension = os.path.splitext(target)[1].lower()
    if extension in _IMAGE_TYPES:
        return _load_image(path, target, extension)
    if extension in _UNSUPPORTED_IMAGE_EXTENSIONS:
        raise UnsupportedImage(
            f"Unsupported image '{target}': only PNG and JPEG images (.png, .jpg, .jpeg) are supported."
        )
    with open(path, "rb") as f:
        data = f.read()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise UnsupportedResourceType(
            f"Unsupported linked file '{target}': it is not UTF-8 text and not a PNG or JPEG image."
        )
    check_no_base64_blob(text, f"linked file '{target}'")
    return text


def load_linked_resources(template_dirs: list[str], resources_list: list[dict], module_name: str) -> dict:
    """The content of each linked file, by target."""
    loaded: dict = {}
    for resource in resources_list:
        target = resource["target"]
        if target not in loaded:
            loaded[target] = load_linked_resource(template_dirs, target, module_name)
    return loaded
