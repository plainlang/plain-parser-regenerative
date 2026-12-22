"""Reading a project: its entry module, the modules it builds on, its test plain files and the files it links."""

from __future__ import annotations

import copy
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from plain_parser._concept_tokens import PREDEFINED_CONCEPTS, defined_names, with_values
from plain_parser._concepts import (
    Entry,
    concepts_of,
    definition_cycles,
    sort_definitions,
    written_cycles,
)
from plain_parser._binding import bind_test_files, discover
from plain_parser._items import concept_entry_lines, concept_of_entry
from plain_parser._links import LinkSite, ResourceMap
from plain_parser._messages import make_finding
from plain_parser._module import module_name, read_module_lines
from plain_parser._structure import Lines
from plain_parser._structure import DEFINITIONS, FUNCTIONAL_SPECS, SECTION_NAMES
from plain_parser._types import Finding, ModuleResult, ProjectResult

IMPLEMENTATION_REQS = "implementation reqs"
LIST_SECTIONS = SECTION_NAMES[:3]
DEFINITION_FAULTS = ("invalid-concept-name", "definition-not-starting-with-concept")


def find_module(name: str, template_dirs: list[str]) -> Path | None:
    """The first `<name>.plain` in the template directories, in order."""
    for directory in template_dirs:
        candidate = Path(directory) / (name + ".plain")
        if candidate.is_file():
            return candidate
    return None


@dataclass
class Source:
    """A module the project reads once: the entry that names it, its file, and what reading it gave."""

    key: str
    file: str
    status: str  # "ok", "missing" or "not-utf8"
    result: ModuleResult | None = None
    lines: Lines = field(default_factory=Lines)

    @property
    def tree(self) -> dict[str, Any] | None:
        return self.result.tree if self.result is not None else None


@dataclass
class NameList:
    """The module names of an `import` or `requires` list: those that read as names, and whether the list reads at all."""

    entries: list[str]
    readable: bool = True
    faulty: bool = False


Entries = dict[str, list[Entry]]


class ProjectReader:
    """The modules of a project and how they build on each other through `import` and `requires`."""

    def __init__(self, template_dirs: list[str]) -> None:
        self.template_dirs = template_dirs
        self.findings: list[Finding] = []
        self.chain: list[str] = []
        self.walk_fault = False
        self._sources: dict[str, Source] = {}
        self._lists: dict[tuple[str, str], NameList] = {}
        self._merged: dict[str, Entries | None] = {}
        self._unmerged: dict[str, bool] = {}
        self._ancestors: dict[str, set[str]] = {}

    # -- reading modules, once

    def source(self, key: str, file: str | None = None) -> Source:
        found = self._sources.get(key)
        if found is not None:
            return found
        file = file or key + ".plain"
        path = find_module(key, self.template_dirs)
        if path is None:
            found = Source(key, file, "missing")
        else:
            try:
                text = path.read_bytes().decode("utf-8")
            except UnicodeDecodeError:
                found = Source(key, file, "not-utf8")
                self.findings.append(make_finding("file-not-utf8", {}, {"file": file}))
            else:
                result, lines = read_module_lines(file, text, self.template_dirs)
                found = Source(key, file, "ok", result, lines)
                self.findings.extend(result.findings)
        self._sources[key] = found
        return found

    def has_tree(self, key: str) -> bool:
        source = self.source(key)
        return source.status == "ok" and source.tree is not None

    def name_list(self, key: str, directive: str) -> NameList:
        cached = self._lists.get((key, directive))
        if cached is not None:
            return cached
        source = self.source(key)
        frontmatter = source.result.frontmatter if source.result is not None else None
        if frontmatter is None:
            found = NameList([], readable=False)
        else:
            value = frontmatter.get(directive)
            if value is None or value == "" or value == []:
                found = NameList([])
            elif isinstance(value, str):
                found = NameList([value])
            elif isinstance(value, list):
                entries = [entry for entry in value if isinstance(entry, str) and entry != ""]
                found = NameList(entries, True, len(entries) != len(value))
            else:
                found = NameList([], readable=False)
        self._lists[(key, directive)] = found
        return found

    def reaches(self, directive: str, start: str, goal: str) -> bool:
        """Whether `goal` is reached from `start` through `directive` entries, one or more steps."""
        seen: set[str] = set()
        pending = [start]
        while pending:
            for entry in self.name_list(pending.pop(), directive).entries:
                if entry == goal:
                    return True
                if entry not in seen:
                    seen.add(entry)
                    pending.append(entry)
        return False

    # -- imports

    def unmerged_import(self, key: str, visiting: frozenset[str] = frozenset()) -> bool:
        """Whether a module has an import, of its own or further down, that cannot be merged."""
        if key in self._unmerged:
            return self._unmerged[key]
        listed = self.name_list(key, "import")
        found = (not listed.readable) or listed.faulty
        if not found:
            for entry in listed.entries:
                if not self.has_tree(entry) or entry == key or self.reaches("import", entry, key):
                    found = True
                elif entry not in visiting and self.unmerged_import(entry, visiting | {key}):
                    found = True
                if found:
                    break
        self._unmerged[key] = found
        return found

    def import_order(self, key: str) -> list[str]:
        """The modules whose items a module merges, each once, its imports' own imports ahead of them."""
        order: list[str] = []
        seen = {key}

        def visit(current: str) -> None:
            for entry in self.name_list(current, "import").entries:
                if entry in seen:
                    continue
                seen.add(entry)
                if self.has_tree(entry):
                    visit(entry)
                    order.append(entry)

        visit(key)
        return order

    def own_entries(self, key: str) -> Entries:
        """The entries of a module's own tree, each with the file, section and place it comes from."""
        source = self.source(key)
        tree = source.tree or {}
        entries: Entries = {}
        for section in SECTION_NAMES:
            if section not in tree:
                continue
            lines = source.lines.items.get(section, [])
            link_lines = source.lines.links.get(section, [])
            entries[section] = [
                Entry(
                    item,
                    key,
                    source.file,
                    section,
                    index,
                    item["id"] if section == FUNCTIONAL_SPECS else None,
                    lines[index] if index < len(lines) else None,
                    link_lines=link_lines[index] if index < len(link_lines) else [],
                )
                for index, item in enumerate(tree[section])
            ]
        return entries

    def merged_entries(self, key: str) -> Entries | None:
        """The entries of a module with those of its imports merged in."""
        if key in self._merged:
            return self._merged[key]
        merged: Entries | None = None
        if self.has_tree(key):
            parts = [self.own_entries(entry) for entry in self.import_order(key)] + [self.own_entries(key)]
            merged = {}
            for section in SECTION_NAMES:
                if section == FUNCTIONAL_SPECS:
                    if section in parts[-1]:
                        merged[section] = parts[-1][section]
                elif any(section in part for part in parts):
                    merged[section] = [entry for part in parts for entry in part.get(section, [])]
        self._merged[key] = merged
        return merged

    def merged_tree(self, key: str) -> dict[str, Any] | None:
        """The tree of a module with the items of its imports merged in."""
        merged = self.merged_entries(key)
        if merged is None:
            return None
        return {section: [entry.item for entry in entries] for section, entries in merged.items()}

    def defined(self, tree: dict[str, Any]) -> set[str]:
        """The concepts the definitions of a tree define."""
        found: set[str] = set()
        for item in tree.get(DEFINITIONS, []):
            found.update(defined_names(with_values(item)))
        return found

    # -- exports

    def export_tokens(self, key: str) -> list[str | None]:
        """The concept each `exported_concepts` entry of a module names, None for an entry that names no one concept."""
        result = self.source(key).result
        frontmatter = result.frontmatter if result is not None else None
        if not frontmatter:
            return []
        return [concept_of_entry(lines) for lines in concept_entry_lines(frontmatter, "exported_concepts")]

    def required_tokens(self, key: str) -> list[str]:
        """The concepts a module lists in its own `required_concepts`."""
        result = self.source(key).result
        frontmatter = result.frontmatter if result is not None else None
        if not frontmatter:
            return []
        found = [concept_of_entry(lines) for lines in concept_entry_lines(frontmatter, "required_concepts")]
        return [concept for concept in found if concept is not None]

    # -- the requires chain

    def ancestors(self, key: str) -> set[str]:
        """The modules a module reaches through `requires`."""
        if key not in self._ancestors:
            found: set[str] = set()
            pending = [key]
            while pending:
                for entry in self.name_list(pending.pop(), "requires").entries:
                    if entry not in found:
                        found.add(entry)
                        pending.append(entry)
            self._ancestors[key] = found
        return self._ancestors[key]

    def walk(self, entry: str) -> None:
        """Walk the `requires` entries from the entry module: the chain, root first, and the faults of the walk."""
        visited: set[str] = set()

        def visit(key: str) -> None:
            visited.add(key)
            source = self.source(key)
            listed = self.name_list(key, "requires")
            if not listed.readable or listed.faulty:
                self.walk_fault = True
            if key != entry and self.unmerged_import(key):
                self.walk_fault = True
            followed: list[str] = []
            checkable = listed.readable
            for name in listed.entries:
                target = self.source(name)
                if target.status == "missing":
                    self.walk_fault = True
                    checkable = False
                    self.findings.append(make_finding("module-not-found", {"module": name}, {"file": source.file}))
                elif target.status == "not-utf8":
                    self.walk_fault = True
                    checkable = False
                elif name == key or key in self.ancestors(name):
                    self.walk_fault = True
                    self.findings.append(make_finding("circular-requires", {"module": name}, {"file": source.file}))
                    if target.tree is not None:
                        followed.append(name)  # its own entries are checked too
                elif target.tree is None:
                    self.walk_fault = True
                else:
                    followed.append(name)
                if target.status == "ok" and not self.name_list(name, "requires").readable:
                    checkable = False
            if checkable:
                self._check_one_line(key, listed.entries)
            for name in followed:
                if name not in visited:
                    visit(name)
            self.chain.append(key)

        visit(entry)

    def _check_one_line(self, key: str, entries: list[str]) -> None:
        for position, name in enumerate(entries):
            for earlier in entries[:position]:
                related = name == earlier or name in self.ancestors(earlier) or earlier in self.ancestors(name)
                if not related:
                    self.walk_fault = True
                    self.findings.append(
                        make_finding("required-modules-not-in-one-line", {"module": name}, {"file": self.source(key).file})
                    )
                    return

    # -- the checks of each module

    def modules_to_check(self) -> list[str]:
        """The chain modules, and every module they import, directly or further down, each once."""
        found = list(self.chain)
        pending = list(self.chain)
        while pending:
            for entry in self.name_list(pending.pop(0), "import").entries:
                if entry not in found and self.source(entry).status == "ok":
                    found.append(entry)
                    pending.append(entry)
        return found

    def check_imports(self, key: str) -> None:
        file = self.source(key).file
        for entry in self.name_list(key, "import").entries:
            target = self.source(entry)
            if target.status == "missing":
                self.findings.append(make_finding("module-not-found", {"module": entry}, {"file": file}))
                continue
            if entry == key or self.reaches("import", entry, key):
                self.findings.append(make_finding("circular-import", {"module": entry}, {"file": file}))
            if target.tree is not None and FUNCTIONAL_SPECS in target.tree:
                self.findings.append(make_finding("imported-module-with-functional-specs", {"module": entry}, {"file": file}))

    def check_exports(self, key: str) -> None:
        source = self.source(key)
        tree = self.merged_tree(key)
        module = source.file[: -len(".plain")]
        defined = self.defined(tree) if tree is not None else set()
        skip_undefined = tree is None or self.unmerged_import(key)
        for concept in self.export_tokens(key):
            if concept is None:
                continue
            if concept in PREDEFINED_CONCEPTS:
                self.findings.append(
                    make_finding("predefined-concept-exported", {"concept": concept}, {"file": source.file}, None, {"module": module})
                )
            elif not skip_undefined and concept not in defined:
                self.findings.append(
                    make_finding("undefined-concept-exported", {"concept": concept}, {"file": source.file}, None, {"module": module})
                )

    def check_renderable(self, key: str) -> None:
        source = self.source(key)
        tree = self.merged_tree(key)
        if tree is None:
            return
        module = source.file[: -len(".plain")]
        if FUNCTIONAL_SPECS not in tree:
            self.findings.append(make_finding("missing-functional-specs", {}, {"file": source.file}, None, {"module": module}))
        elif not tree.get(IMPLEMENTATION_REQS) and not self.unmerged_import(key):
            self.findings.append(make_finding("missing-implementation-reqs", {}, {"file": source.file}, None, {"module": module}))

    # -- the entries of a chain module

    def final_entries(self, key: str) -> Entries | None:
        """The entries of a module with its imports merged and the definitions it receives through `requires` added."""
        merged = self.merged_entries(key)
        if merged is None:
            return None
        entries: Entries = {section: list(found) for section, found in merged.items()}
        if self.walk_fault:
            return entries
        definitions = list(entries.get(DEFINITIONS, []))
        for name in self.name_list(key, "requires").entries:
            exporter = self.merged_entries(name)
            if exporter is None:
                continue
            for concept in self.export_tokens(name):
                if concept is None:
                    continue
                for entry in exporter.get(DEFINITIONS, []):
                    if concept in defined_names(entry.text):
                        if not any(entry.item == known.item for known in definitions):
                            definitions.append(
                                Entry(entry.item, entry.key, entry.file, entry.section, entry.index, None, entry.line, True)
                            )
                        break
        if definitions or DEFINITIONS in entries:
            entries[DEFINITIONS] = definitions
        return entries

    def definition_faults(self, entry: Entry) -> bool:
        """Whether the definitions item an entry holds fails with `invalid-concept-name` or `definition-not-starting-with-concept`."""
        result = self.source(entry.key).result
        return result is not None and any(
            found.name in DEFINITION_FAULTS and found.about.get("item") == entry.number
            for found in result.findings
            if found.about.get("section") == DEFINITIONS
        )


def tree_of(entries: Entries, sort: bool = True) -> dict[str, Any]:
    """The tree dictionary of entries, the definitions in order of use, each item copied."""
    tree: dict[str, Any] = {}
    for section in SECTION_NAMES:
        if section not in entries:
            continue
        found = entries[section]
        if section == DEFINITIONS and sort:
            found = sort_definitions(found)
        tree[section] = [copy.deepcopy(entry.item) for entry in found]
    return tree


def link_collection_findings(file: str, tree: dict[str, Any]) -> list[Finding]:
    """A finding for each distinct link of a tree whose text names another target or whose target has another text."""
    pairs: list[tuple[str, str]] = []

    def collect(links: list[dict[str, str]] | None) -> None:
        for link in links or []:
            pair = (link["text"], link["target"])
            if pair not in pairs:
                pairs.append(pair)

    for section in SECTION_NAMES:
        for entry in tree.get(section, []):
            collect(entry.get("linked_resources"))
            for scenarios in ("conformance_tests", "acceptance_tests"):
                for scenario in entry.get(scenarios, []) if section == FUNCTIONAL_SPECS else []:
                    collect(scenario.get("linked_resources"))
    findings: list[Finding] = []
    for text, target in pairs:
        if any(other_text == text and other_target != target for other_text, other_target in pairs):
            findings.append(make_finding("same-link-text-for-two-files", {"text": text, "target": target}, {"file": file}))
        if any(other_target == target and other_text != text for other_text, other_target in pairs):
            findings.append(make_finding("same-file-under-two-link-texts", {"text": text, "target": target}, {"file": file}))
    return findings


# -- the concept checks of the chain modules


def _concept_list(concepts: list[str]) -> str:
    return ", ".join(concepts)


def concept_checks(reader: ProjectReader, entries: dict[str, Entries]) -> list[Finding]:
    """The concept findings of each chain module with its entries; undefined concepts once for all of them."""
    findings: list[Finding] = []
    undefined: dict[tuple[Any, ...], dict[str, Any]] = {}
    for key in reader.chain:
        found = entries.get(key)
        if found is None or reader.unmerged_import(key):
            continue
        file = reader.source(key).file
        about = {"file": file}
        definitions = found.get(DEFINITIONS, [])

        defined_counts: dict[str, int] = {}
        order: list[str] = []
        for entry in definitions:
            for concept in concepts_of(entry).defined:
                defined_counts[concept] = defined_counts.get(concept, 0) + 1
                if concept not in order:
                    order.append(concept)
        for concept in order:
            if concept in PREDEFINED_CONCEPTS:
                defined_counts[concept] += 1
        twice = [concept for concept in order if defined_counts[concept] > 1]
        if twice:
            findings.append(
                make_finding("concept-defined-twice", {"concepts": twice}, about, None, {"concept_list": _concept_list(twice)})
            )
        defined = set(order)

        own_defined = {
            concept for entry in definitions if not entry.received for concept in concepts_of(entry).defined
        }
        required: list[str] = []
        for member in reader.import_order(key):
            for concept in reader.required_tokens(member):
                if concept not in own_defined and concept not in required:
                    required.append(concept)
        if required:
            findings.append(
                make_finding(
                    "required-concept-not-defined", {"concepts": required}, about, None, {"concept_list": _concept_list(required)}
                )
            )

        unseen_concepts: list[str] = []
        unseen_definitions: list[str] = []
        unseen_homes: list[str] = []
        ancestors = reader.ancestors(key)
        for entry in definitions:
            if not entry.received:
                continue
            for concept in concepts_of(entry).used:
                if concept in defined or concept in unseen_concepts:
                    continue
                homes = [name for name in reader.chain if name in ancestors and concept in reader.export_tokens(name)]
                if homes:
                    unseen_concepts.append(concept)
                    unseen_definitions.append(entry.text)
                    unseen_homes.append(homes[0])
        if unseen_concepts:
            module = file[: -len(".plain")]
            lines = "\n".join(
                f"  {concept}, used in `{definition}`: add '{home}' to requires."
                for concept, definition, home in zip(unseen_concepts, unseen_definitions, unseen_homes)
            )
            findings.append(
                make_finding(
                    "definition-from-requires-uses-concept-not-required",
                    {"concepts": unseen_concepts, "definitions": unseen_definitions, "homes": unseen_homes},
                    about,
                    None,
                    {"module": module, "lines": lines},
                )
            )

        excused = set(required) | set(unseen_concepts)
        for section, section_entries in found.items():
            for entry in section_entries:
                seen_here: dict[str, int] = {}
                for concept in concepts_of(entry).used:
                    occurrence = seen_here.get(concept, 0)
                    seen_here[concept] = occurrence + 1
                    if concept in defined or concept in excused:
                        continue
                    fault = undefined.setdefault(
                        (entry.file, entry.section, entry.index, concept, occurrence),
                        {"entry": entry, "concept": concept, "modules": []},
                    )
                    fault["modules"].append(key)

        skip_cycles = bool(twice) or any(reader.definition_faults(entry) for entry in definitions)
        if not skip_cycles:
            count, cycles, names, owners = definition_cycles(definitions)
            if cycles:
                findings.append(_cycle_finding(about, count, cycles, names, owners))

    for fault in undefined.values():
        entry = fault["entry"]
        where: dict[str, Any] = {"file": entry.file, "section": entry.section}
        if entry.func_id is not None:
            where["func_id"] = entry.func_id
        else:
            where["item"] = entry.number
        findings.append(
            make_finding(
                "undefined-concept",
                {"concept": fault["concept"], "markdown": entry.text, "chain_modules": fault["modules"]},
                where,
                entry.line,
                {"group": entry.section},
            )
        )
    return findings


def _cycle_finding(about: dict[str, Any], count: int, cycles: list[list[int]], names: list[str], owners: list[Entry | None]) -> Finding:
    listed = written_cycles(cycles, names)[:10]
    if count > 10:
        header = (
            "Plain syntax error: Found more than 10 cycles in concept definitions. Cycles are not allowed.\n"
            "Showing the first 10."
        )
    else:
        header = f"Plain syntax error: Found {count} cycle(s) in concept definitions. Cycles are not allowed."
    lines = []
    for number, (members, text) in enumerate(listed, start=1):
        texts: list[str] = []
        for place in members[:-1]:
            owner = owners[place]
            if owner is not None and owner.text not in texts:
                texts.append(owner.text)
        lines.append(f"\n\nCycle {number}: {text}\n" + "\n".join(texts))
    return make_finding(
        "circular-definitions",
        {"count": count, "cycles": [text for _, text in listed]},
        about,
        None,
        {"header": header, "cycle_lines": "".join(lines)},
    )


def _site(entry: Entry, index: int, link: dict[str, str]) -> LinkSite:
    """The link site of the `index`th link of an entry of a module."""
    about: dict[str, Any] = {"file": entry.file, "section": entry.section}
    if entry.func_id is not None:
        about["func_id"] = entry.func_id
    else:
        about["item"] = entry.number
    line = entry.link_lines[index] if index < len(entry.link_lines) else entry.line
    return LinkSite(None, link["text"], link["target"], line, about)


def read_project(
    path: str,
    template_dirs: list[str],
    tests_folders: list[str],
    require_test_files: bool,
    load_linked_files: bool,
) -> ProjectResult:
    file_name = path.replace("\\", "/").rsplit("/", 1)[-1]
    if not file_name.endswith(".plain") or file_name == ".plain":
        suffix = os.path.splitext(file_name)[1]
        return ProjectResult(None, None, None, [make_finding("file-extension-not-plain", {"suffix": suffix}, {"file": file_name})])

    name = module_name(file_name)
    reader = ProjectReader(template_dirs)
    entry = reader.source(name, file_name)
    if entry.status == "missing":
        return ProjectResult(None, None, None, [make_finding("module-not-found", {"module": name}, {"file": file_name})])
    if entry.status == "not-utf8":
        return ProjectResult(None, None, None, reader.findings)

    reader.walk(name)
    for key in reader.modules_to_check():
        reader.check_imports(key)
        reader.check_exports(key)
    for key in reader.chain:
        reader.check_renderable(key)

    entries: dict[str, Entries] = {}
    for key in reader.chain:
        final = reader.final_entries(key)
        if final is not None:
            entries[key] = final

    entry_dir = os.path.dirname(path) or "."
    resources = ResourceMap(template_dirs, entry_dir)
    for key in reader.modules_to_check():
        for section_entries in reader.own_entries(key).values():
            for each in section_entries:
                for index, link in enumerate(each.item.get("linked_resources", [])):
                    resources.locate(_site(each, index, link))

    test_files: list[dict[str, str]] | None = None
    if tests_folders or require_test_files:
        bound_files, binding_findings, bound = bind_test_files(
            reader, entries, discover(tests_folders, entry_dir), resources
        )
        reader.findings.extend(binding_findings)
        if tests_folders:
            test_files = bound_files
        if require_test_files and not reader.walk_fault:
            for key in reader.chain:
                for each in entries.get(key, {}).get(FUNCTIONAL_SPECS, []):
                    if (key, each.func_id) not in bound:
                        reader.findings.append(
                            make_finding(
                                "functionality-without-test-file",
                                {},
                                {"file": each.file, "section": FUNCTIONAL_SPECS, "func_id": each.func_id},
                                each.line,
                                {"module": each.file[: -len(".plain")]},
                            )
                        )

    if not reader.walk_fault:
        reader.findings.extend(concept_checks(reader, entries))

    modules: list[dict[str, Any]] = []
    for key in reader.chain:
        module: dict[str, Any] = {"name": key}
        if key in entries:
            tree = tree_of(entries[key])
            module["tree"] = tree
            reader.findings.extend(link_collection_findings(reader.source(key).file, tree))
        modules.append(module)

    if load_linked_files:
        resources.load()
    reader.findings.extend(resources.findings)
    mapped = resources.entries if (resources.entries or tests_folders) else None
    return ProjectResult(None if reader.walk_fault else modules, test_files, mapped, reader.findings)
