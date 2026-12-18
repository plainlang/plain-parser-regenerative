"""The concept checks of a module of the requires chain: duplicates, requirements, received and undefined concepts,
definition cycles, and the order of the definitions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterator

from plain_parser._concept_tokens import PREDEFINED_CONCEPTS, defined_names, tokens_of, with_values

CYCLE_LIMIT = 11
LISTED_CYCLES = 10


@dataclass
class Entry:
    """An item or a functionality of a tree, with where it comes from: its module, its section and its place there."""

    item: dict[str, Any]
    key: str
    file: str
    section: str
    index: int
    func_id: str | None
    line: int | None
    received: bool = False
    link_lines: list[int] = field(default_factory=list)

    @property
    def number(self) -> int | None:
        return None if self.func_id is not None else self.index + 1

    @property
    def text(self) -> str:
        """The markdown of the entry with each code variable it records written as its value."""
        return with_values(self.item)

    def origin(self) -> tuple[str, str, int]:
        return (self.file, self.section, self.index)


@dataclass
class Concepts:
    """What the markdown of an entry defines and uses."""

    defined: list[str]
    used: list[str]  # each occurrence, in reading order


def concepts_of(entry: Entry) -> Concepts:
    text = entry.text
    defined = defined_names(text) if entry.section == "definitions" else []
    own = set(defined)
    used = [token for token in tokens_of(text) if token not in PREDEFINED_CONCEPTS and token not in own]
    return Concepts(defined, used)


# -- the order of the definitions


def sort_definitions(entries: list[Entry]) -> list[Entry]:
    """The definition entries in an order where each follows every other defining a concept it uses, placing concepts in rounds."""
    info = [concepts_of(entry) for entry in entries]
    number: dict[str, int] = {}
    for found in info:
        for concept in found.defined + found.used:
            number.setdefault(concept, len(number))
    defining: dict[str, int] = {}
    for position, found in enumerate(info):
        for concept in found.defined:
            defining.setdefault(concept, position)
    uses: dict[str, set[str]] = {concept: set() for concept in defining}
    for position, found in enumerate(info):
        for concept in found.defined:
            uses[concept].update(use for use in found.used if use in defining)

    place: dict[str, int] = {}
    remaining = set(defining)
    while remaining:
        ready = [concept for concept in remaining if all(use in place for use in uses[concept])]
        if not ready:
            ready = list(remaining)  # a cycle: the order is not promised
        if not place:
            ready.sort(key=lambda concept: number[concept])
        else:
            ready.sort(
                key=lambda concept: (
                    max((place[use] for use in uses[concept] if use in place), default=-1),
                    defining[concept],
                    number[concept],
                )
            )
        for concept in ready:
            place[concept] = len(place)
            remaining.discard(concept)

    def item_place(position: int) -> tuple[int, int]:
        defined = info[position].defined
        return (max((place[concept] for concept in defined if concept in place), default=len(place)), position)

    order = sorted(range(len(entries)), key=item_place)
    return [entries[position] for position in order]


# -- the cycles of the definition graph


def _components(nodes: set[int], edges: dict[int, list[int]]) -> list[set[int]]:
    """The strongly connected components of the graph on `nodes`, by Tarjan's algorithm, each of two nodes or more."""
    index: dict[int, int] = {}
    low: dict[int, int] = {}
    on_stack: set[int] = set()
    stack: list[int] = []
    found: list[set[int]] = []
    counter = 0
    for root in sorted(nodes):
        if root in index:
            continue
        work: list[tuple[int, Iterator[int]]] = [(root, iter([n for n in edges.get(root, []) if n in nodes]))]
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on_stack.add(root)
        while work:
            node, neighbours = work[-1]
            for neighbour in neighbours:
                if neighbour not in index:
                    index[neighbour] = low[neighbour] = counter
                    counter += 1
                    stack.append(neighbour)
                    on_stack.add(neighbour)
                    work.append((neighbour, iter([n for n in edges.get(neighbour, []) if n in nodes])))
                    break
                if neighbour in on_stack:
                    low[node] = min(low[node], index[neighbour])
            else:
                work.pop()
                if work:
                    parent = work[-1][0]
                    low[parent] = min(low[parent], low[node])
                if low[node] == index[node]:
                    component: set[int] = set()
                    while True:
                        member = stack.pop()
                        on_stack.discard(member)
                        component.add(member)
                        if member == node:
                            break
                    if len(component) > 1:
                        found.append(component)
    return found


def _circuits(start: int, nodes: set[int], edges: dict[int, list[int]]) -> Iterator[list[int]]:
    """Every elementary cycle through `start` in the graph on `nodes`, by Johnson's algorithm, neighbours in order."""
    blocked: dict[int, bool] = {node: False for node in nodes}
    waiting: dict[int, set[int]] = {node: set() for node in nodes}

    def neighbours(node: int) -> list[int]:
        return [n for n in edges.get(node, []) if n in nodes]

    def unblock(node: int) -> None:
        pending = [node]
        while pending:
            current = pending.pop()
            if blocked[current]:
                blocked[current] = False
                pending.extend(waiting[current])
                waiting[current].clear()

    path = [start]
    blocked[start] = True
    frames: list[list[Any]] = [[start, iter(neighbours(start)), False]]
    while frames:
        frame = frames[-1]
        node, iterator = frame[0], frame[1]
        descended = False
        for neighbour in iterator:
            if neighbour == start:
                yield list(path)
                frame[2] = True
            elif not blocked[neighbour]:
                path.append(neighbour)
                blocked[neighbour] = True
                frames.append([neighbour, iter(neighbours(neighbour)), False])
                descended = True
                break
        if descended:
            continue
        if frame[2]:
            unblock(node)
        else:
            for neighbour in neighbours(node):
                waiting[neighbour].add(node)
        frames.pop()
        path.pop()
        if frames and frame[2]:
            frames[-1][2] = True


def definition_cycles(entries: list[Entry]) -> tuple[int, list[list[int]], list[str], list[Entry | None]]:
    """The elementary cycles of the definition graph, up to eleven, as the search finds them.

    Gives their number, the cycles as lists of definition positions in the direction a definition uses its concept,
    the concepts in definition order, and the entry that defines each."""
    info = [concepts_of(entry) for entry in entries]
    names: list[str] = []
    owner: list[Entry | None] = []
    for position, found in enumerate(info):
        for concept in found.defined:
            if concept not in names:
                names.append(concept)
                owner.append(entries[position])
    where = {name: place for place, name in enumerate(names)}
    edges: dict[int, set[int]] = {place: set() for place in range(len(names))}
    for found in info:
        for concept in found.defined:
            for use in found.used:
                if use in where and use not in found.defined:
                    edges[where[use]].add(where[concept])
    ordered = {place: sorted(targets) for place, targets in edges.items()}
    components = _components(set(ordered), ordered)
    cycles: list[list[int]] = []
    while components and len(cycles) < CYCLE_LIMIT:
        component = min(components, key=min)
        components.remove(component)
        start = min(component)
        for cycle in _circuits(start, component, ordered):
            cycles.append(cycle)
            if len(cycles) == CYCLE_LIMIT:
                break
        component.discard(start)
        components.extend(_components(component, ordered))
    return len(cycles), cycles, names, owner


def written_cycles(cycles: list[list[int]], names: list[str]) -> list[tuple[list[int], str]]:
    """The cycles as they are written, from the earliest-defined concept, each concept followed by one its definition
    uses, listed by first concept, then length, then the positions of their concepts."""
    written = [[cycle[0]] + list(reversed(cycle[1:])) + [cycle[0]] for cycle in cycles]
    written.sort(key=lambda each: (each[0], len(each), each))
    return [(each, " -> ".join(names[place] for place in each)) for each in written]
