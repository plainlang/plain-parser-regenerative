"""Questions about the concepts a text uses."""

import re
from typing import Any

_TOKEN = re.compile(r"(?<![A-Za-z0-9]):[+\-.0-9A-Za-z_]+:")
_DEF_START = re.compile(r"- (:[^:]+:)")
_DEF_NEXT = re.compile(r"\s*,\s*(:[^:]+:)")
_PREDEFINED = {
    ":ConformanceTests:", ":UnitTests:", ":AcceptanceTest:", ":AcceptanceTests:",
    ":Implementation:", ":plainDefinitions:", ":plainImplementationReqs:",
    ":plainFunctionality:", ":plainTestReqs:", ":plainImplementationCode:",
}  # fmt: skip


def _defined(tree: dict[str, Any]) -> set[str]:
    return set(_defined_list(tree))


def _defined_list(tree: dict[str, Any]) -> list[str]:
    """Every defined name of the tree's definitions, in order, repeats kept."""
    names: list[str] = []
    for entry in tree.get("definitions") or []:
        text = entry["markdown"]
        for cv in entry.get("code_variables") or []:
            v = cv["value"]
            text = text.replace("{{ " + cv["name"] + " }}", v if isinstance(v, str) else str(v))
        m = _DEF_START.search(text)
        if m is None:
            continue
        names.append(m.group(1))
        pos = m.end()
        while (n := _DEF_NEXT.match(text, pos)) is not None:
            names.append(n.group(1))
            pos = n.end()
    return names


def undefined_concepts(text: str, tree: dict[str, Any]) -> list[str]:
    known = _defined(tree) | _PREDEFINED
    found: list[str] = []
    for m in _TOKEN.finditer(text):
        if m.group(0) not in known and m.group(0) not in found:
            found.append(m.group(0))
    return found


def _item_defs(entry: dict[str, Any]) -> tuple[str, list[str]] | None:
    """(text, defined names) of a definitions item, or None when it has no Definition."""
    text = entry["markdown"]
    for cv in entry.get("code_variables") or []:
        v = cv["value"]
        text = text.replace("{{ " + cv["name"] + " }}", v if isinstance(v, str) else str(v))
    m = _DEF_START.search(text)
    if m is None:
        return None
    names = [m.group(1)]
    pos = m.end()
    while (n := _DEF_NEXT.match(text, pos)) is not None:
        names.append(n.group(1))
        pos = n.end()
    return text, names


def _components(nodes: list[int], adj: dict[int, list[int]]) -> list[list[int]]:
    """Tarjan's strongly connected components, with its own stack."""
    allowed = set(nodes)
    index: dict[int, int] = {}
    low: dict[int, int] = {}
    on: set[int] = set()
    stack: list[int] = []
    out: list[list[int]] = []
    for root in nodes:
        if root in index:
            continue
        work = [(root, iter([w for w in adj[root] if w in allowed]))]
        index[root] = low[root] = len(index)
        stack.append(root)
        on.add(root)
        while work:
            v, it = work[-1]
            for w in it:
                if w not in index:
                    index[w] = low[w] = len(index)
                    stack.append(w)
                    on.add(w)
                    work.append((w, iter([x for x in adj[w] if x in allowed])))
                    break
                if w in on:
                    low[v] = min(low[v], index[w])
            else:
                work.pop()
                if work:
                    p = work[-1][0]
                    low[p] = min(low[p], low[v])
                if low[v] == index[v]:
                    comp = []
                    while True:
                        w = stack.pop()
                        on.discard(w)
                        comp.append(w)
                        if w == v:
                            break
                    out.append(comp)
    return out


def definition_cycles(tree: dict[str, Any]) -> dict[str, Any] | None:
    """Elementary cycles of the definition graph: None when it has none or must not be checked."""
    items = []
    for entry in tree.get("definitions") or []:
        got = _item_defs(entry)
        if got is None or any(_TOKEN.fullmatch(n) is None for n in got[1]):
            return None
        items.append(got)
    pos: dict[str, int] = {}
    owner: dict[int, int] = {}
    order: list[str] = []
    for i, (_t, names) in enumerate(items):
        for n in names:
            if n in pos or n in _PREDEFINED:
                return None
            pos[n] = len(order)
            owner[len(order)] = i
            order.append(n)
    edges: dict[int, set[int]] = {i: set() for i in range(len(order))}
    for text, names in items:
        defd = set(names)
        used = {u for u in _TOKEN.findall(text) if u in pos and u not in defd}
        for u in used:
            for d in names:
                edges[pos[u]].add(pos[d])
    adj = {k: sorted(v) for k, v in edges.items()}
    found: list[list[int]] = []
    for s in range(len(order)):
        if len(found) > 10:
            break
        comp = next((c for c in _components(list(range(s, len(order))), adj) if s in c), [])
        if len(comp) < 2 and s not in adj[s]:
            continue
        allowed = set(comp)
        path = [s]
        on = {s}
        its = [iter([w for w in adj[s] if w in allowed])]
        while its and len(found) <= 10:
            for w in its[-1]:
                if w == s:
                    if len(path) > 1:
                        found.append(list(path))
                        if len(found) > 10:
                            break
                elif w not in on:
                    path.append(w)
                    on.add(w)
                    its.append(iter([x for x in adj[w] if x in allowed]))
                    break
            else:
                its.pop()
                on.discard(path.pop())
    if not found:
        return None
    written = [[p[0], *reversed(p[1:])] for p in found]
    written.sort(key=lambda c: (c[0], len(c), c))
    count = len(written)
    shown = written[:10]
    cycles = [" -> ".join(order[i] for i in [*c, c[0]]) for c in shown]
    defs = []
    for c in shown:
        seen: list[int] = []
        for i in c:
            if owner[i] not in seen:
                seen.append(owner[i])
        defs.append([items[i][0] for i in seen])
    return {"count": count, "cycles": cycles, "defs": defs}


def sort_definitions(tree: dict[str, Any]) -> list[dict[str, Any]]:
    """The tree's definition items in definition order, placing concepts in rounds."""
    items = list(tree.get("definitions") or [])
    number: dict[str, int] = {}
    uses: dict[str, list[str]] = {}
    owner: dict[str, int] = {}
    item_names: list[list[str]] = []
    for i, entry in enumerate(items):
        got = _item_defs(entry)
        if got is None:
            item_names.append([])
            continue
        text, names = got
        item_names.append(names)
        used: list[str] = []
        for m in _TOKEN.finditer(text):
            t = m.group(0)
            if t not in names and t not in _PREDEFINED and t not in used:
                used.append(t)
        for c in names + used:
            number.setdefault(c, len(number))
        for c in names:
            owner.setdefault(c, i)
            uses.setdefault(c, [])
            uses[c] += [u for u in used if u not in uses[c]]
    for c in number:
        uses.setdefault(c, [])
    place: dict[str, tuple[int, int]] = {}
    order: list[str] = []
    todo = sorted(number, key=number.get)
    rnd = 0
    while todo:
        ready = [c for c in todo if all(u in place and place[u][0] < rnd for u in uses[c])]
        if not ready:
            break

        def key(c: str) -> tuple[int, int]:
            if not uses[c]:
                return (-1, number[c])
            last = max((place[u] for u in uses[c]), key=lambda p: (p[0], p[1]))
            return (last[1], owner.get(c, 0))

        ready.sort(key=key)
        for pos, c in enumerate(ready):
            place[c] = (rnd, pos)
            order.append(c)
        todo = [c for c in todo if c not in place]
        rnd += 1
    rank = {c: n for n, c in enumerate(order)}
    big = len(order)

    def item_key(i: int) -> tuple[int, int]:
        names = item_names[i]
        if not names:
            return (big, i)
        return (max(rank.get(c, big) for c in names), i)

    return [items[i] for i in sorted(range(len(items)), key=item_key)]
