import { describe, expect, it } from "vitest";

import type { GraphData } from "@/lib/api";
import { computeLayout, placementPosition, shortLabel } from "@/lib/graph-layout";

function node(id: number, path: string) {
  return { id, path, language: null };
}

describe("shortLabel", () => {
  it("keeps the last two path segments", () => {
    expect(shortLabel("a/b/c/d.ts")).toBe("c/d.ts");
  });
  it("returns the whole path when there is one segment", () => {
    expect(shortLabel("main.py")).toBe("main.py");
  });
});

describe("computeLayout", () => {
  it("hides isolated nodes and places connected ones", () => {
    const data: GraphData = {
      nodes: [node(1, "a.py"), node(2, "b.py"), node(3, "lonely.py")],
      edges: [{ source: 1, target: 2 }],
    };
    const { placements, hidden } = computeLayout(data);
    expect(hidden).toBe(1);
    expect(placements.map((p) => p.id).sort()).toEqual([1, 2]);
  });

  it("layers a chain left to right", () => {
    const data: GraphData = {
      nodes: [node(1, "a"), node(2, "b"), node(3, "c")],
      edges: [
        { source: 1, target: 2 },
        { source: 2, target: 3 },
      ],
    };
    const cols = new Map(computeLayout(data).placements.map((p) => [p.id, p.col]));
    expect(cols.get(1)).toBe(0);
    expect(cols.get(2)).toBe(1);
    expect(cols.get(3)).toBe(2);
  });

  it("does not loop forever on a pure cycle and places every node", () => {
    const data: GraphData = {
      nodes: [node(1, "a"), node(2, "b")],
      edges: [
        { source: 1, target: 2 },
        { source: 2, target: 1 },
      ],
    };
    const { placements, hidden } = computeLayout(data);
    expect(hidden).toBe(0);
    expect(placements).toHaveLength(2);
  });

  it("maps a placement to a deterministic pixel position", () => {
    expect(placementPosition({ id: 1, path: "a", col: 2, row: 1 })).toEqual({
      x: 2 * 240 + 24,
      y: 1 * 64 + 24,
    });
  });
});
