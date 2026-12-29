"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import {
  deleteProject,
  listProjects,
  type ProjectDetail,
} from "@/lib/api";
import { StatusBadge } from "@/components/status-badge";

export function ProjectsList() {
  const [projects, setProjects] = useState<ProjectDetail[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setProjects(await listProjects());
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load projects");
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // Poll while any project is still analysing.
  useEffect(() => {
    const anyActive = projects?.some(
      (p) => p.status === "analyzing" || p.status === "created",
    );
    if (!anyActive) return;
    const t = setInterval(load, 2000);
    return () => clearInterval(t);
  }, [projects, load]);

  async function onDelete(id: number, name: string) {
    if (!confirm(`Delete project "${name}" and all its analysis data?`)) return;
    try {
      await deleteProject(id);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed");
    }
  }

  if (error) {
    return (
      <p className="rounded-lg border border-rose-500/30 bg-rose-500/5 p-4 text-sm text-rose-300">
        {error}
      </p>
    );
  }

  if (projects === null) {
    return <p className="px-1 text-sm text-zinc-500">Loading projects…</p>;
  }

  if (projects.length === 0) {
    return (
      <div className="flex flex-col items-center gap-3 rounded-xl border border-dashed border-white/10 py-10 text-center">
        <p className="text-sm text-zinc-400">No repositories analysed yet.</p>
        <Link
          href="/add"
          className="rounded-md bg-sky-500/90 px-3.5 py-2 text-sm font-medium text-zinc-950 transition hover:bg-sky-400"
        >
          Add a repository
        </Link>
      </div>
    );
  }

  return (
    <ul className="space-y-3">
      {projects.map((p) => (
        <li
          key={p.id}
          className="flex items-center justify-between gap-4 rounded-xl border border-white/10 bg-white/[0.02] p-4"
        >
          <Link href={`/projects/${p.id}`} className="min-w-0 flex-1">
            <div className="flex items-center gap-3">
              <span className="truncate font-medium text-zinc-100">{p.name}</span>
              <StatusBadge status={p.status} />
            </div>
            <p className="mt-1 truncate text-xs text-zinc-500">
              {p.source_type === "git" ? "Git" : "ZIP"} · {p.source_ref}
            </p>
            <p className="mt-1 text-xs text-zinc-500">
              {p.file_count} files · {p.finding_count} findings
            </p>
          </Link>
          <button
            onClick={() => onDelete(p.id, p.name)}
            className="shrink-0 rounded-md border border-white/10 px-2.5 py-1 text-xs text-zinc-400 transition hover:border-rose-500/40 hover:text-rose-300"
          >
            Delete
          </button>
        </li>
      ))}
    </ul>
  );
}
