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
import { computeLayout, placementPosition, shortLabel } from "@/lib/graph-layout";

/** Turn the pure layout into styled React Flow nodes/edges. */
function buildLayout(
  data: GraphData,
  selectedId: number | null,
  cycleIds: Set<number>,
  hubIds: Set<number>,
): { nodes: Node[]; edges: Edge[]; hidden: number } {
  const { placements, hidden } = computeLayout(data);

  const nodes: Node[] = placements.map((p) => {
    const selected = p.id === selectedId;
    const inCycle = cycleIds.has(p.id);
    const isHub = hubIds.has(p.id);
    const border = selected
      ? "2px solid #818cf8"
      : inCycle
        ? "1px solid #f59e0b"
        : "1px solid rgba(255,255,255,0.14)";
    return {
      id: String(p.id),
      position: placementPosition(p),
      data: {
        label: (
          <span
            title={p.path}
            style={{
              display: "block",
              overflow: "hidden",
              textOverflow: "ellipsis",
              whiteSpace: "nowrap",
            }}
          >
            {shortLabel(p.path)}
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

  return { nodes, edges, hidden };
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
