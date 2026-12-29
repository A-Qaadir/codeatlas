"""Tests for cycle detection and highly-connected module analysis."""

from __future__ import annotations

from graph.analysis import degrees, find_cycles, highly_connected


def test_find_cycles_detects_scc() -> None:
    adj = {1: {2}, 2: {3}, 3: {1}, 4: {2}}
    cycles = find_cycles(adj)
    assert cycles == [[1, 2, 3]]


def test_find_cycles_none_for_dag() -> None:
    adj = {1: {2}, 2: {3}, 3: set()}
    assert find_cycles(adj) == []


def test_find_cycles_self_dependency() -> None:
    assert find_cycles({5: {5}}) == [[5]]


def test_degrees_and_highly_connected() -> None:
    adj = {1: {2}, 2: {3}, 3: {1}, 4: {2}}
    nodes = [1, 2, 3, 4]
    d = degrees(adj, nodes)
    assert d[2] == (2, 1)  # imported by 1 and 4; imports 3

    hubs = highly_connected(adj, nodes, threshold=3)
    assert hubs[0][0] == 2  # node 2 is the most connected
