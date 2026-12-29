"use client";

import { useEffect, useMemo } from "react";
import {
  Background,
  Controls,
  MarkerType,
  ReactFlow,
  useEdgesState,
  useNodesState,
  type Edge,
  type Node,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";

import type { GraphData } from "@/lib/api";

/** Last two path segments (parentdir/name), to disambiguate like-named files. */
function shortLabel(path: string): string {
  const parts = path.split("/").filter(Boolean);
  if (parts.length <= 1) return path;
  return parts.slice(-2).join("/");
}

/** Deterministic left-to-right layered layout (longest-path, cycle-bounded). */
function buildLayout(
  data: GraphData,
  selectedId: number | null,
  cycleIds: Set<number>,
  hubIds: Set<number>,
): { nodes: Node[]; edges: Edge[]; hidden: number } {
  const inEdges = new Set<number>();
  data.edges.forEach((e) => {
    inEdges.add(e.source);
    inEdges.add(e.target);
  });
  const connected = data.nodes.filter((n) => inEdges.has(n.id));

  // Cycle-safe BFS layering (shortest path from roots); longest-path would push
  // nodes in a cycle arbitrarily far right.
  const adj = new Map<number, number[]>();
  const indeg = new Map<number, number>();
  connected.forEach((n) => {
    adj.set(n.id, []);
    indeg.set(n.id, 0);
  });
  for (const e of data.edges) {
    if (adj.has(e.source) && adj.has(e.target)) {
      adj.get(e.source)!.push(e.target);
      indeg.set(e.target, (indeg.get(e.target) ?? 0) + 1);
    }
  }

  const layer: Record<number, number> = {};
  const queue: number[] = [];
  connected.forEach((n) => {
    if ((indeg.get(n.id) ?? 0) === 0) {
      layer[n.id] = 0;
      queue.push(n.id);
    }
  });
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
  connected.forEach((n) => {
    if (layer[n.id] === undefined) layer[n.id] = 0;
  });

  const byLayer: Record<number, number[]> = {};
  connected.forEach((n) => {
    (byLayer[layer[n.id]] ??= []).push(n.id);
  });

  const pathById = new Map(data.nodes.map((n) => [n.id, n.path]));
  const nodes: Node[] = connected.map((n) => {
    const col = layer[n.id];
    const row = byLayer[col].indexOf(n.id);
    const selected = n.id === selectedId;
    const inCycle = cycleIds.has(n.id);
    const isHub = hubIds.has(n.id);
    const border = selected
      ? "2px solid #818cf8"
      : inCycle
        ? "1px solid #f59e0b"
        : "1px solid rgba(255,255,255,0.14)";
    return {
      id: String(n.id),
      position: { x: col * 240 + 24, y: row * 64 + 24 },
      data: {
        label: (
          <span
            title={n.path}
            style={{
              display: "block",
              overflow: "hidden",
              textOverflow: "ellipsis",
              whiteSpace: "nowrap",
            }}
          >
            {shortLabel(n.path)}
          </span>
        ),
      },
      draggable: false,
      style: {
        background: selected ? "#312e81" : isHub ? "#1e1b4b" : "#18181b",
        color: "#e4e4e7",
        border,
        borderRadius: 8,
        padding: "6px 10px",
        fontSize: 12,
        width: 180,
        textAlign: "left" as const,
      },
    };
  });

  const edges: Edge[] = data.edges.map((e, i) => {
    const touchesSelected =
      selectedId !== null && (e.source === selectedId || e.target === selectedId);
    return {
      id: `e${i}`,
      source: String(e.source),
      target: String(e.target),
      style: {
        stroke: touchesSelected ? "#818cf8" : "rgba(255,255,255,0.16)",
        strokeWidth: touchesSelected ? 1.6 : 1,
      },
      markerEnd: {
        type: MarkerType.ArrowClosed,
        color: touchesSelected ? "#818cf8" : "rgba(255,255,255,0.3)",
      },
    };
  });

  return { nodes, edges, hidden: data.nodes.length - connected.length };
}

export function DependencyGraph({
  data,
  selectedId,
  cycleIds,
  hubIds,
  onSelect,
}: {
  data: GraphData;
  selectedId: number | null;
  cycleIds: Set<number>;
  hubIds: Set<number>;
  onSelect: (fileId: number) => void;
}) {
  const { nodes: layoutNodes, edges: layoutEdges, hidden } = useMemo(
    () => buildLayout(data, selectedId, cycleIds, hubIds),
    [data, selectedId, cycleIds, hubIds],
  );

  const [nodes, setNodes, onNodesChange] = useNodesState(layoutNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(layoutEdges);

  useEffect(() => setNodes(layoutNodes), [layoutNodes, setNodes]);
  useEffect(() => setEdges(layoutEdges), [layoutEdges, setEdges]);

  if (data.edges.length === 0) {
    return (
      <div className="flex h-full items-center justify-center p-6 text-center text-sm text-zinc-500">
        No internal dependencies were resolved for this project.
      </div>
    );
  }

  return (
    <div className="relative h-full w-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onNodeClick={(_, node) => onSelect(Number(node.id))}
        nodesDraggable={false}
        fitView
        proOptions={{ hideAttribution: true }}
        minZoom={0.1}
      >
        <Background color="rgba(255,255,255,0.06)" gap={20} />
        <Controls showInteractive={false} />
      </ReactFlow>
      {hidden > 0 && (
        <span className="pointer-events-none absolute bottom-2 right-2 rounded bg-black/40 px-2 py-1 text-[11px] text-zinc-400">
          {hidden} unconnected file{hidden === 1 ? "" : "s"} hidden
        </span>
      )}
    </div>
  );
}
