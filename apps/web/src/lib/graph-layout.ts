/**
 * Pure graph-layout maths for the dependency graph, kept free of React/JSX so it
 * can be unit-tested. The component in dependency-graph.tsx turns these
 * placements into styled React Flow nodes.
 */

import type { GraphData } from "@/lib/api";

/** Last two path segments (parentdir/name), to disambiguate like-named files. */
export function shortLabel(path: string): string {
  const parts = path.split("/").filter(Boolean);
  if (parts.length <= 1) return path;
  return parts.slice(-2).join("/");
}

export interface NodePlacement {
  id: number;
  path: string;
  col: number;
  row: number;
}

export interface GraphLayout {
  /** Placements for nodes that participate in at least one edge. */
  placements: NodePlacement[];
  /** Count of nodes with no edges (hidden from the canvas). */
  hidden: number;
}

/**
 * Deterministic left-to-right layered layout. Only nodes touched by an edge are
 * placed; isolated nodes are reported via `hidden`. Layering is a cycle-safe BFS
 * (shortest path from roots) so a node inside a cycle is not pushed arbitrarily
 * far right; if every node is in a cycle, the first connected node seeds layer 0.
 */
export function computeLayout(data: GraphData): GraphLayout {
  const inEdges = new Set<number>();
  for (const e of data.edges) {
    inEdges.add(e.source);
    inEdges.add(e.target);
  }
  const connected = data.nodes.filter((n) => inEdges.has(n.id));

  const adj = new Map<number, number[]>();
  const indeg = new Map<number, number>();
  for (const n of connected) {
    adj.set(n.id, []);
    indeg.set(n.id, 0);
  }
  for (const e of data.edges) {
    if (adj.has(e.source) && adj.has(e.target)) {
      adj.get(e.source)!.push(e.target);
      indeg.set(e.target, (indeg.get(e.target) ?? 0) + 1);
    }
  }

  const layer: Record<number, number> = {};
  const queue: number[] = [];
  for (const n of connected) {
    if ((indeg.get(n.id) ?? 0) === 0) {
      layer[n.id] = 0;
      queue.push(n.id);
    }
  }
  if (queue.length === 0 && connected.length > 0) {
    layer[connected[0].id] = 0; // all nodes are in cycles: seed with the first
    queue.push(connected[0].id);
  }
  const visited = new Set<number>(queue);
  while (queue.length) {
    const u = queue.shift()!;
    for (const v of adj.get(u) ?? []) {
      if (!visited.has(v)) {
        visited.add(v);
        layer[v] = (layer[u] ?? 0) + 1;
        queue.push(v);
      }
    }
  }
  for (const n of connected) {
    if (layer[n.id] === undefined) layer[n.id] = 0;
  }

  const byLayer: Record<number, number[]> = {};
  for (const n of connected) {
    (byLayer[layer[n.id]] ??= []).push(n.id);
  }

  const placements: NodePlacement[] = connected.map((n) => {
    const col = layer[n.id];
    const row = byLayer[col].indexOf(n.id);
    return { id: n.id, path: n.path, col, row };
  });

  return { placements, hidden: data.nodes.length - connected.length };
}

/** Pixel position for a placement (shared by the component and tests). */
export function placementPosition(p: NodePlacement): { x: number; y: number } {
  return { x: p.col * 240 + 24, y: p.row * 64 + 24 };
}
