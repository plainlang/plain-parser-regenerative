"""Reads a spec plain file into its spec tree."""

import copy
import os
import re
from dataclasses import dataclass, field

import frontmatter

from plain_parser import concept_utils, linked_resources, liquid_templates, loaders, plain_spec
from plain_parser.exceptions import (
    ImportedModuleWithFunctionalitiesError,
    MissingFunctionalitiesError,
    ModuleDoesNotExistError,
    PlainSyntaxError,
)
from plain_parser.fences import FenceTracker

PLAIN_SOURCE_FILE_EXTENSION = ".plain"

FUNC_ID_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MARKER_PATTERN = re.compile(r"^\*\*\*(.+?)\*\*\*\s*$")
HEADING_PATTERN = re.compile(r"^(#{1,6})(?:\s+(.*?))?\s*$")

LIST_KEYS = ("imports", "base", "exported_concepts", "required_concepts")
OUTDATED_KEYS = {"requires": "base", "import": "imports"}
TEST_SECTIONS = (plain_spec.CONFORMANCE_TESTS_SECTION, plain_spec.ACCEPTANCE_TESTS_SECTION)


def get_filename_from_module_name(module_name: str) -> str:
    return module_name + PLAIN_SOURCE_FILE_EXTENSION


def get_module_name_from_filename(filename: str) -> str:
    name = filename.replace(os.sep, "/")
    if name.endswith(PLAIN_SOURCE_FILE_EXTENSION):
        name = name[: -len(PLAIN_SOURCE_FILE_EXTENSION)]
    return name


def read_module_plain_source(module_name: str, template_dirs: list[str]) -> str:
    path = loaders.resolve_linked_resource(template_dirs, get_filename_from_module_name(module_name))
    if path is None:
        raise ModuleDoesNotExistError(f"Module does not exist ({module_name}).")
    with open(path, encoding="utf-8") as f:
        return f.read()


def syntax_error(place: str, line: int | None, message: str) -> PlainSyntaxError:
    where = f"Syntax error at line {line} in {place}" if line is not None else f"Syntax error in {place}"
    return PlainSyntaxError(f"Plain syntax error: {where}: {message}")


def normalize_line_endings(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def split_frontmatter(text: str, place: str) -> tuple[dict, list[tuple[int, str]]]:
    """The frontmatter keys and the numbered lines that come after the frontmatter."""
    lines = normalize_line_endings(text).split("\n")
    numbered = list(enumerate(lines, start=1))
    if not lines or lines[0].strip() != "---":
        return {}, numbered
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return {}, numbered
    try:
        metadata = frontmatter.loads("\n".join(lines[: end + 1]) + "\n").metadata
    except Exception as e:
        raise PlainSyntaxError(f"Plain syntax error: Invalid frontmatter in {place}: {e}")
    if not isinstance(metadata, dict):
        raise PlainSyntaxError(f"Plain syntax error: Invalid frontmatter in {place}: it must hold keys with values.")
    return metadata, numbered[end + 1 :]


def read_list_key(metadata: dict, key: str, place: str) -> list[str]:
    """The entries of a list key. A single value is a list of one."""
    if key not in metadata:
        return []
    value = metadata[key]
    entries = value if isinstance(value, list) else [value]
    result = []
    for entry in entries:
        if isinstance(entry, dict) and len(entry) == 1 and next(iter(entry.values())) is None:
            # `- :Concept:` without quotes is read by YAML as a key without a value.
            entry = f"{next(iter(entry))}:"
        if not isinstance(entry, str) or not entry.strip():
            raise PlainSyntaxError(
                f"Plain syntax error: Invalid value of the frontmatter key `{key}:` in {place}. "
                "Give one name or a list of names, without empty entries."
            )
        result.append(entry.strip())
    return result


@dataclass
class Frontmatter:
    imports: list[str] = field(default_factory=list)
    base: list[str] = field(default_factory=list)
    exported_concepts: list[str] = field(default_factory=list)
    required_concepts: list[str] = field(default_factory=list)


def read_frontmatter(metadata: dict, place: str) -> Frontmatter:
    for old, new in OUTDATED_KEYS.items():
        if old in metadata:
            raise PlainSyntaxError(
                f"Plain syntax error: {place.capitalize()} uses `{old}:`, an outdated format. Rename it to `{new}:`."
            )
    return Frontmatter(**{key: read_list_key(metadata, key, place) for key in LIST_KEYS})


@dataclass
class RawEntry:
    line: int
    lines: list[str]
    func_id: str | None = None

    @property
    def text(self) -> str:
        lines = list(self.lines)
        while lines and not lines[-1].strip():
            lines.pop()
        while lines and not lines[0].strip():
            lines.pop(0)
        return "\n".join(lines)


def split_sections(lines: list[tuple[int, str]], place: str) -> dict[str, list[RawEntry]]:
    """The entries of each section of a module, in file order. Comment lines are left out."""
    sections: dict[str, list[RawEntry]] = {}
    section = None
    fences = FenceTracker()
    fence_line = None
    for number, line in lines:
        entries = sections.get(section)
        if entries:
            # Inside a fenced code block of an entry, every line is text.
            was_open = fences.is_open
            if fences.feed(line):
                if not was_open:
                    fence_line = number
                entries[-1].lines.append(line)
                continue
        if liquid_templates.is_comment(line):
            continue
        stripped = line.strip()
        marker = MARKER_PATTERN.match(line)
        if marker:
            name = marker.group(1)
            if name in TEST_SECTIONS:
                raise syntax_error(
                    place,
                    number,
                    f"The `{name}` section is not allowed in a spec plain file; test scenarios are in test plain files.",
                )
            if name not in plain_spec.SECTIONS:
                raise syntax_error(
                    place, number, f"Invalid section (`{name}`). Allowed sections: {', '.join(plain_spec.SECTIONS)}."
                )
            if name in sections:
                raise syntax_error(place, number, f"Duplicate section (`{name}`).")
            if name == plain_spec.DEFINITIONS and sections:
                raise syntax_error(place, number, "The `definitions` section must be the first section.")
            section = name
            sections[section] = []
            continue
        if not stripped:
            if entries:
                entries[-1].lines.append(line)
            continue
        if section is None:
            raise syntax_error(place, number, f"Content before the first section (`{stripped}`).")
        heading = HEADING_PATTERN.match(line)
        if section != plain_spec.FUNCTIONAL_REQUIREMENTS:
            if heading:
                raise syntax_error(
                    place, number, f"A heading is allowed only in the functional specs section (`{stripped}`)."
                )
            if line.startswith("- "):
                entries.append(RawEntry(number, [line]))
            elif line[0] in " \t" and entries:
                entries[-1].lines.append(line)
            else:
                raise syntax_error(
                    place, number, f"Invalid content in the `{section}` section (`{stripped}`). Each item starts with `- `."
                )
            continue
        if heading:
            func_id = heading.group(2) or ""
            if len(heading.group(1)) != 1:
                raise syntax_error(
                    place,
                    number,
                    f"Invalid heading level {len(heading.group(1))} (`{func_id}`). A functionality heading is `# <func-id>`.",
                )
            if not FUNC_ID_PATTERN.fullmatch(func_id):
                raise syntax_error(
                    place,
                    number,
                    f"Invalid func-id (`{func_id}`). A func-id is lowercase letters and digits, with single hyphens between them.",
                )
            if any(entry.func_id == func_id for entry in entries):
                raise syntax_error(place, number, f"Duplicate func-id `{func_id}`.")
            entries.append(RawEntry(number, [], func_id))
            continue
        if not entries:
            raise syntax_error(
                place, number, f"Content before the first `# <func-id>` heading in the functional specs section (`{stripped}`)."
            )
        entries[-1].lines.append(line)
    if fences.is_open:
        raise syntax_error(place, fence_line, "The code block is not closed.")
    for entry in sections.get(plain_spec.FUNCTIONAL_REQUIREMENTS, []):
        if not entry.text:
            raise syntax_error(place, entry.line, f"Functionality `{entry.func_id}` has no body.")
    return sections


def build_tree(
    sections: dict[str, list[RawEntry]],
    template_dirs: list[str],
    place: str,
    code_variables: liquid_templates.CodeVariables,
) -> dict:
    def build_entry(entry: RawEntry) -> tuple[str, list[dict], list[dict]]:
        markdown, variables = code_variables.restore(entry.text)
        markdown, links = linked_resources.record_links(
            markdown, template_dirs, lambda message: syntax_error(place, entry.line, message)
        )
        return markdown, links, variables

    tree: dict = {}
    for name in plain_spec.LIST_SECTIONS:
        items = []
        for entry in sections.get(name) or []:
            markdown, links, variables = build_entry(entry)
            item: dict = {"markdown": markdown}
            if links:
                item["linked_resources"] = links
            if variables:
                item["code_variables"] = variables
            items.append(item)
        if items:
            tree[name] = items
    if plain_spec.FUNCTIONAL_REQUIREMENTS in sections:
        functionalities = []
        for entry in sections[plain_spec.FUNCTIONAL_REQUIREMENTS]:
            markdown, links, variables = build_entry(entry)
            functionality = {
                "id": entry.func_id,
                "markdown": markdown,
                "linked_resources": links,
                plain_spec.CONFORMANCE_TESTS: [],
                plain_spec.ACCEPTANCE_TESTS: [],
            }
            if variables:
                functionality["code_variables"] = variables
            functionalities.append(functionality)
        tree[plain_spec.FUNCTIONAL_REQUIREMENTS] = functionalities
    return tree


def check_complete(tree: dict, module_name: str) -> None:
    """A module needs a functionality and an implementation req."""
    if plain_spec.FUNCTIONAL_REQUIREMENTS not in tree:
        raise MissingFunctionalitiesError(
            f"Module '{module_name}' has no functional specs section. At least one functionality is required."
        )
    if not tree[plain_spec.FUNCTIONAL_REQUIREMENTS]:
        raise PlainSyntaxError(
            f"Plain syntax error: The functional specs section of module '{module_name}' has no functionality."
        )
    if not tree.get(plain_spec.NON_FUNCTIONAL_REQUIREMENTS):
        raise PlainSyntaxError(
            f"Plain syntax error: Module '{module_name}' has functionalities but no implementation reqs. "
            "At least one implementation req is required."
        )


def render_lines(
    lines: list[tuple[int, str]], template_dirs: list[str], place: str
) -> tuple[list[tuple[int, str]], liquid_templates.CodeVariables]:
    """Render the numbered lines of a file with Liquid. The line numbers go on from the first line."""
    first = lines[0][0] if lines else 1
    rendered, code_variables = liquid_templates.render("\n".join(line for _, line in lines), template_dirs, place)
    loaders.check_no_base64_blob(rendered, place)
    return list(enumerate(rendered.split("\n"), start=first)), code_variables


def check_file_name(plain_source_file_name: str) -> str:
    """The module name of a module file name."""
    extension = os.path.splitext(plain_source_file_name)[1]
    if extension != PLAIN_SOURCE_FILE_EXTENSION:
        raise PlainSyntaxError(
            f"Plain syntax error: Invalid plain file extension: {extension or '(none)'}. "
            f"A module file name ends with {PLAIN_SOURCE_FILE_EXTENSION}."
        )
    return get_module_name_from_filename(plain_source_file_name)


@dataclass
class ModuleFile:
    """One module file as it was read: its frontmatter and its own entries."""

    name: str
    frontmatter: Frontmatter
    tree: dict


@dataclass
class Module:
    """One module with the entries of its imported modules and the shared definitions of its base modules."""

    name: str
    frontmatter: Frontmatter
    tree: dict
    own_concepts: list[str]
    ancestors: list["Module"]


def read_module_file(module_name: str, template_dirs: list[str]) -> ModuleFile:
    place = f"module '{module_name}'"
    text = read_module_plain_source(module_name, template_dirs)
    loaders.check_no_base64_blob(text, place)
    metadata, lines = split_frontmatter(text, place)
    module_frontmatter = read_frontmatter(metadata, place)
    for key in ("exported_concepts", "required_concepts"):
        for token in getattr(module_frontmatter, key):
            if not concept_utils.CONCEPT_PATTERN.fullmatch(token):
                raise PlainSyntaxError(
                    f"Plain syntax error: Invalid entry `{token}` of the frontmatter key `{key}:` in {place}. "
                    "Each entry is a concept, e.g. `:Name:`."
                )
    lines, code_variables = render_lines(lines, template_dirs, place)
    tree = build_tree(split_sections(lines, place), template_dirs, place, code_variables)
    return ModuleFile(module_name, module_frontmatter, tree)


class ModuleLoader:
    """Reads the modules of one parse call. Each module is read once."""

    def __init__(self, template_dirs: list[str]) -> None:
        self.template_dirs = template_dirs
        self.files: dict[str, ModuleFile] = {}
        self.modules: dict[str, Module] = {}

    def read(self, module_name: str) -> ModuleFile:
        if module_name not in self.files:
            self.files[module_name] = read_module_file(module_name, self.template_dirs)
        return self.files[module_name]

    def imported_modules(self, module: ModuleFile) -> list[ModuleFile]:
        """The modules that a module imports, directly or through other modules. Each one once, used ones first."""
        result: list[ModuleFile] = []

        def visit(name: str, path: list[str]) -> None:
            if name in path:
                cycle = " -> ".join([*path[path.index(name) :], name])
                raise PlainSyntaxError(f"Plain syntax error: Found a cycle in the imports of modules: {cycle}.")
            if any(imported.name == name for imported in result):
                return
            imported = self.read(name)
            if plain_spec.FUNCTIONAL_REQUIREMENTS in imported.tree:
                raise ImportedModuleWithFunctionalitiesError(
                    f"Imported module '{name}' has a functional specs section. "
                    "A module with functionalities cannot be imported."
                )
            for following in imported.frontmatter.imports:
                visit(following, [*path, name])
            result.append(imported)

        for name in module.frontmatter.imports:
            visit(name, [module.name])
        return result

    def load(self, module_name: str, descendants: tuple[str, ...] = ()) -> Module:
        """Read and check a module and every module of its base chain."""
        if module_name in descendants:
            cycle = " -> ".join([*descendants[descendants.index(module_name) :], module_name])
            raise PlainSyntaxError(f"Plain syntax error: Found a cycle in the base modules: {cycle}.")
        if module_name in self.modules:
            return self.modules[module_name]
        place = f"module '{module_name}'"
        module_file = self.read(module_name)
        imported = self.imported_modules(module_file)

        tree: dict = {}
        for section in plain_spec.LIST_SECTIONS:
            entries = [entry for source in [*imported, module_file] for entry in source.tree.get(section, [])]
            if entries:
                tree[section] = copy.deepcopy(entries)
        if plain_spec.FUNCTIONAL_REQUIREMENTS in module_file.tree:
            tree[plain_spec.FUNCTIONAL_REQUIREMENTS] = copy.deepcopy(module_file.tree[plain_spec.FUNCTIONAL_REQUIREMENTS])
        check_complete(tree, module_name)
        own_concepts, _ = concept_utils.collect_concepts(tree)

        missing = [
            token
            for source in imported
            for token in source.frontmatter.required_concepts
            if token not in own_concepts
        ]
        if missing:
            raise PlainSyntaxError(
                f"Plain syntax error: {place.capitalize()} must define the concept(s) that its imported modules "
                f"require: {', '.join(dict.fromkeys(missing))}."
            )
        for token in module_file.frontmatter.exported_concepts:
            if token in concept_utils.DEFAULT_CONCEPTS:
                raise PlainSyntaxError(
                    f"Plain syntax error: {place.capitalize()} lists the predefined concept {token} in "
                    "`exported_concepts:`. A predefined concept cannot be shared."
                )
            if token not in own_concepts:
                raise PlainSyntaxError(
                    f"Plain syntax error: {place.capitalize()} lists the concept {token} in `exported_concepts:` "
                    "but does not define it."
                )

        base_modules = [self.load(name, (*descendants, module_name)) for name in module_file.frontmatter.base]
        ancestors = line_of_ancestors(base_modules, place)
        shared = []
        for base_module in base_modules:
            for definition in shared_definitions(base_module):
                if definition not in shared and definition not in tree.get(plain_spec.DEFINITIONS, []):
                    shared.append(definition)
        if shared:
            own_definitions = tree.pop(plain_spec.DEFINITIONS, [])
            tree = {plain_spec.DEFINITIONS: [*shared, *own_definitions], **tree}

        concept_utils.validate_concepts(tree, place)
        module = Module(module_name, module_file.frontmatter, tree, own_concepts, ancestors)
        self.modules[module_name] = module
        return module


def line_of_ancestors(base_modules: list[Module], place: str) -> list[Module]:
    """The ancestors of a module, the deepest first. The base modules must all be on one line of ancestors."""
    lines = sorted(([*base.ancestors, base] for base in base_modules), key=len)
    longest = lines[-1] if lines else []
    names = [module.name for module in longest]
    for line in lines:
        if [module.name for module in line] != names[: len(line)]:
            raise PlainSyntaxError(
                f"Plain syntax error: The base modules of {place} are not on one line of ancestors: "
                f"{', '.join(base.name for base in base_modules)}. A module has one chain of base modules."
            )
    return longest


def shared_definitions(base_module: Module) -> list[dict]:
    """The definitions that a module shares: those of its exported concepts, and the definitions these use."""
    definitions = base_module.tree.get(plain_spec.DEFINITIONS, [])
    owner: dict[str, int] = {}
    for index, definition in enumerate(definitions):
        for concept in concept_utils.defined_concepts(definition["markdown"]):
            owner.setdefault(concept, index)
    needed: set[int] = set()
    pending = [owner[token] for token in base_module.frontmatter.exported_concepts if token in owner]
    while pending:
        index = pending.pop()
        if index not in needed:
            needed.add(index)
            pending.extend(
                owner[concept]
                for concept in concept_utils.find_concepts(definitions[index]["markdown"])
                if concept in owner
            )
    return [copy.deepcopy(definitions[index]) for index in sorted(needed)]


def plain_file_parser(plain_source_file_name: str, template_dirs: list[str]) -> tuple[str, dict, list[str]]:
    """Read a module file and check its base chain. Returns the module name, the spec tree and the base module names."""
    module_name = check_file_name(plain_source_file_name)
    module = ModuleLoader(template_dirs).load(module_name)
    return module_name, module.tree, list(module.frontmatter.base)


def parse_module_chain(plain_file_name: str, template_dirs: list[str]) -> list[tuple[str, dict]]:
    """The name and the spec tree of each module of the base chain: the deepest ancestor first, the entry module last."""
    module = ModuleLoader(template_dirs).load(check_file_name(plain_file_name))
    return [(member.name, member.tree) for member in [*module.ancestors, module]]
