"""Graph analyses over the resolved dependency graph.

Operates on a plain adjacency mapping ``node -> set(neighbours)`` so it is pure
and trivially testable, independent of the database.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Mapping

Node = Hashable
Adjacency = Mapping[Node, set[Node]]


def find_cycles(adjacency: Adjacency) -> list[list[Node]]:
    """Return dependency cycles via Tarjan's strongly-connected components.

    A cycle is any SCC with more than one node, plus any node with a self-edge.
    Node order within a component is deterministic (sorted by str).
    """
    index_counter = [0]
    stack: list[Node] = []
    on_stack: set[Node] = set()
    indices: dict[Node, int] = {}
    lowlink: dict[Node, int] = {}
    components: list[list[Node]] = []

    nodes = list(adjacency.keys())

    def strongconnect(v: Node) -> None:
        # Iterative Tarjan to avoid recursion limits on large graphs.
        work = [(v, iter(sorted(adjacency.get(v, ()), key=str)))]
        indices[v] = lowlink[v] = index_counter[0]
        index_counter[0] += 1
        stack.append(v)
        on_stack.add(v)

        while work:
            node, it = work[-1]
            advanced = False
            for w in it:
                if w not in indices:
                    indices[w] = lowlink[w] = index_counter[0]
                    index_counter[0] += 1
                    stack.append(w)
                    on_stack.add(w)
                    work.append((w, iter(sorted(adjacency.get(w, ()), key=str))))
                    advanced = True
                    break
                if w in on_stack:
                    lowlink[node] = min(lowlink[node], indices[w])
            if advanced:
                continue

            work.pop()
            if lowlink[node] == indices[node]:
                component: list[Node] = []
                while True:
                    w = stack.pop()
                    on_stack.discard(w)
                    component.append(w)
                    if w == node:
                        break
                components.append(component)
            if work:
                parent = work[-1][0]
                lowlink[parent] = min(lowlink[parent], lowlink[node])

    for n in nodes:
        if n not in indices:
            strongconnect(n)

    cycles: list[list[Node]] = []
    for comp in components:
        if len(comp) > 1:
            cycles.append(sorted(comp, key=str))
        elif len(comp) == 1 and comp[0] in adjacency.get(comp[0], ()):
            cycles.append(comp)  # self-dependency
    return cycles


def degrees(adjacency: Adjacency, nodes: Iterable[Node]) -> dict[Node, tuple[int, int]]:
    """Return ``node -> (fan_in, fan_out)`` over the directed graph."""
    fan_out = {n: len(adjacency.get(n, ())) for n in nodes}
    fan_in: dict[Node, int] = {n: 0 for n in nodes}
    for src, targets in adjacency.items():
        for t in targets:
            if t in fan_in:
                fan_in[t] += 1
    return {n: (fan_in.get(n, 0), fan_out.get(n, 0)) for n in fan_out}


def highly_connected(
    adjacency: Adjacency, nodes: Iterable[Node], threshold: int
) -> list[tuple[Node, int, int]]:
    """Nodes whose fan_in + fan_out >= threshold, most-connected first."""
    result = [
        (n, fin, fout)
        for n, (fin, fout) in degrees(adjacency, nodes).items()
        if fin + fout >= threshold
    ]
    result.sort(key=lambda x: (x[1] + x[2]), reverse=True)
    return result
