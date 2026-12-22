"""Where the files that modules and scenarios link are, which of them the project maps, and what they hold."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from plain_parser._items import LinkRecord, link_faults, target_faults
from plain_parser._messages import make_finding
from plain_parser._text import base64_blob_lengths
from plain_parser._types import Finding


@dataclass
class Location:
    """Where a link target is: a file found in a template directory, a folder, a file outside, or nowhere."""

    kind: str  # "file", "folder", "outside" or "missing"
    directory: str = ""
    path: str = ""
    real: str = ""


def locate(target: str, template_dirs: list[str]) -> Location:
    """The first file at the target in the template directories, in order; a folder does not hide a later file."""
    folder = ""
    for directory in template_dirs:
        candidate = os.path.join(directory, target)
        if os.path.isfile(candidate):
            real = os.path.realpath(candidate)
            for each in template_dirs:
                base = os.path.realpath(each)
                if real == base or real.startswith(base.rstrip(os.sep) + os.sep):
                    return Location("file", directory, candidate, real)
            return Location("outside", directory, candidate, real)
        if not folder and os.path.isdir(candidate):
            folder = candidate
    if folder:
        return Location("folder", path=folder, real=os.path.realpath(folder))
    return Location("missing")


def resource_path(directory: str, target: str, entry_dir: str) -> str:
    """The path of a located target: its directory joined with the target, relative to the entry module's directory."""
    return os.path.relpath(os.path.join(directory, target), entry_dir or ".").replace(os.sep, "/")


@dataclass
class LinkSite:
    """A link occurrence, with where it sits and, for a link of a scenario, the file and scenario it is in."""

    record: LinkRecord | None
    text: str
    target: str
    line: int | None
    about: dict[str, Any]
    scenario_file: str | None = None
    scenario_id: str | None = None

    def where(self) -> str:
        if self.scenario_file is None:
            return ""
        return f" in test plain file '{self.scenario_file}', scenario `{self.scenario_id}`"

    def fields(self, fields: dict[str, Any]) -> dict[str, Any]:
        if self.scenario_file is None:
            return fields
        return {**fields, "file": self.scenario_file, "scenario_id": self.scenario_id}


class ResourceMap:
    """The files the project links, once each, and the faults of locating and loading them."""

    def __init__(self, template_dirs: list[str], entry_dir: str) -> None:
        self.template_dirs = template_dirs
        self.entry_dir = entry_dir
        self.findings: list[Finding] = []
        self.entries: dict[str, dict[str, str]] = {}
        self._found: dict[str, str] = {}

    def check_scenario_link(self, site: LinkSite) -> None:
        """The faults of a link of a scenario that a module's link has too, as the link itself fails them."""
        assert site.record is not None
        for name, fields in link_faults(site.record):
            self.findings.append(
                make_finding(name, site.fields(fields), site.about, site.line, {"where": site.where()})
            )
        self.locate(site)

    def locate(self, site: LinkSite) -> None:
        """Locate a link of a module or a scenario unless its target alone is at fault."""
        if target_faults(site.target):
            return
        found = locate(site.target, self.template_dirs)
        where = {"where": site.where()}
        if found.kind == "missing":
            lines = "\n".join(f"  {number}. {each}" for number, each in enumerate(self.template_dirs, start=1))
            self.findings.append(
                make_finding(
                    "link-target-not-found",
                    site.fields({"target": site.target, "directories": list(self.template_dirs)}),
                    site.about,
                    site.line,
                    {**where, "directory_lines": lines},
                )
            )
        elif found.kind == "folder":
            self.findings.append(
                make_finding(
                    "link-target-is-folder",
                    site.fields({"target": site.target, "path": found.real}),
                    site.about,
                    site.line,
                    where,
                )
            )
        elif found.kind == "outside":
            self.findings.append(
                make_finding(
                    "link-target-outside-project-folders",
                    site.fields({"target": site.target, "path": found.real}),
                    site.about,
                    site.line,
                    where,
                )
            )
        elif site.target not in self.entries:
            self.entries[site.target] = {"path": resource_path(found.directory, site.target, self.entry_dir)}
            self._found[site.target] = found.path

    def load(self) -> None:
        """Read each mapped file as UTF-8 text, giving the fault of each that is not, holds a blob or is gone."""
        for target, entry in self.entries.items():
            about = {"file": entry["path"]}
            try:
                with open(self._found[target], "rb") as handle:
                    data = handle.read()
            except FileNotFoundError:
                self.findings.append(make_finding("linked-file-no-longer-there", {"target": target}, about))
                continue
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                self.findings.append(make_finding("linked-file-not-text", {"target": target}, about))
                continue
            lengths = base64_blob_lengths(text)
            for length in lengths:
                self.findings.append(
                    make_finding("base64-data-in-linked-file", {"target": target, "length": length}, about)
                )
            if not lengths:
                entry["text"] = text
