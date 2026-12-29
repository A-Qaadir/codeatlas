"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { DependencyGraph } from "@/components/dependency-graph";
import { DetailPanel, type Focus } from "@/components/detail-panel";
import { SearchBox } from "@/components/search-box";
import {
  getGraph,
  getProject,
  listFindings,
  type Finding,
  type GraphData,
} from "@/lib/api";

export function GraphExplorer({ id }: { id: number }) {
  const [graph, setGraph] = useState<GraphData | null>(null);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [name, setName] = useState(`Project #${id}`);
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [focus, setFocus] = useState<Focus | null>(null);

  useEffect(() => {
    const ac = new AbortController();
    Promise.all([
      getGraph(id, ac.signal),
      listFindings(id, ac.signal),
      getProject(id, ac.signal),
    ])
      .then(([g, f, p]) => {
        setGraph(g);
        setFindings(f);
        setName(p.name);
        // Default selection: the most-connected file, for immediate context.
        const degree = new Map<number, number>();
        for (const e of g.edges) {
          degree.set(e.source, (degree.get(e.source) ?? 0) + 1);
          degree.set(e.target, (degree.get(e.target) ?? 0) + 1);
        }
        let best: number | null = null;
        let bestDeg = -1;
        for (const [nid, d] of degree) {
          if (d > bestDeg) {
            best = nid;
            bestDeg = d;
          }
        }
        setSelectedId(best);
      })
      .catch((e) => {
        if (!ac.signal.aborted) setError(e instanceof Error ? e.message : "Failed to load graph");
      });
    return () => ac.abort();
  }, [id]);

  const idByPath = useMemo(() => {
    const m = new Map<string, number>();
    graph?.nodes.forEach((n) => m.set(n.path, n.id));
    return m;
  }, [graph]);

  const cycleIds = useMemo(() => {
    const s = new Set<number>();
    for (const f of findings) {
      if (f.category !== "circular_dependency") continue;
      for (const p of (f.evidence.files as string[]) ?? []) {
        const nid = idByPath.get(p);
        if (nid !== undefined) s.add(nid);
      }
    }
    return s;
  }, [findings, idByPath]);

  const hubIds = useMemo(() => {
    const s = new Set<number>();
    for (const f of findings) {
      if (f.category !== "highly_connected") continue;
      const nid = idByPath.get(f.evidence.path as string);
      if (nid !== undefined) s.add(nid);
    }
    return s;
  }, [findings, idByPath]);

  const selectFile = (fileId: number) => {
    setSelectedId(fileId);
    setFocus(null);
  };

  return (
    <div className="flex flex-col gap-3">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Link href={`/projects/${id}`} className="text-sm text-zinc-400 hover:text-zinc-200">
            ← {name}
          </Link>
          <span className="text-sm font-medium text-zinc-200">Graph explorer</span>
        </div>
        <SearchBox
          projectId={id}
          onPick={(fileId, f) => {
            setSelectedId(fileId);
            setFocus(f);
          }}
        />
      </header>

      {error && <p className="text-sm text-rose-300">{error}</p>}

      <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
        <div className="h-[78vh] overflow-hidden rounded-xl border border-white/10 bg-white/[0.02]">
          {graph ? (
            <DependencyGraph
              data={graph}
              selectedId={selectedId}
              cycleIds={cycleIds}
              hubIds={hubIds}
              onSelect={selectFile}
            />
          ) : (
            <p className="p-4 text-sm text-zinc-500">Loading graph…</p>
          )}
        </div>

        <div className="h-[78vh] overflow-hidden rounded-xl border border-white/10 bg-white/[0.02]">
          {selectedId !== null ? (
            <DetailPanel
              projectId={id}
              fileId={selectedId}
              externalFocus={focus}
              onSelectFile={selectFile}
            />
          ) : (
            <p className="p-4 text-sm text-zinc-500">
              Select a node in the graph, or search, to inspect a file.
            </p>
          )}
        </div>
      </div>

      <p className="flex flex-wrap gap-4 text-[11px] text-zinc-500">
        <span><span className="mr-1 inline-block h-2 w-2 rounded-sm bg-amber-500 align-middle" />in a cycle</span>
        <span><span className="mr-1 inline-block h-2 w-2 rounded-sm bg-indigo-900 align-middle ring-1 ring-white/20" />highly connected</span>
        <span>Arrow points from importer → imported file.</span>
      </p>
    </div>
  );
}
