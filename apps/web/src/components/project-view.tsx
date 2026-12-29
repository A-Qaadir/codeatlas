"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";

import { AiSummary } from "@/components/ai-summary";
import { FileTree } from "@/components/file-tree";
import { FindingsPanel } from "@/components/findings-panel";
import { RoutesPanel } from "@/components/routes-panel";
import { StatusBadge } from "@/components/status-badge";
import {
  deleteProject,
  getProject,
  listFiles,
  listFindings,
  listRoutes,
  reanalyzeProject,
  reportUrl,
  type Finding,
  type ProjectDetail,
  type RepoFile,
  type RouteInfo,
} from "@/lib/api";

export function ProjectView({ id }: { id: number }) {
  const router = useRouter();

  const [project, setProject] = useState<ProjectDetail | null>(null);
  const [files, setFiles] = useState<RepoFile[]>([]);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [routes, setRoutes] = useState<RouteInfo[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const p = await getProject(id);
      setProject(p);
      if (p.status === "completed") {
        const [f, fd, rt] = await Promise.all([
          listFiles(id),
          listFindings(id),
          listRoutes(id),
        ]);
        setFiles(f);
        setFindings(fd);
        setRoutes(rt);
      }
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load project");
    }
  }, [id]);

  useEffect(() => {
    if (Number.isNaN(id)) return;
    load();
  }, [id, load]);

  // Poll while analysis is in progress.
  useEffect(() => {
    if (!project) return;
    if (project.status !== "analyzing" && project.status !== "created") return;
    const t = setInterval(load, 1500);
    return () => clearInterval(t);
  }, [project, load]);

  const languages = useMemo(() => {
    const counts = new Map<string, number>();
    for (const f of files) {
      const lang = f.language ?? "other";
      counts.set(lang, (counts.get(lang) ?? 0) + 1);
    }
    return [...counts.entries()].sort((a, b) => b[1] - a[1]);
  }, [files]);

  async function onReanalyze() {
    try {
      await reanalyzeProject(id);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Re-analyse failed");
    }
  }

  async function onDelete() {
    if (!project) return;
    if (!confirm(`Delete "${project.name}" and all its analysis data?`)) return;
    await deleteProject(id);
    router.push("/");
  }

  if (error) {
    return (
      <div className="space-y-4">
        <Link href="/" className="text-sm text-sky-400 hover:underline">
          ← Dashboard
        </Link>
        <p className="rounded-md border border-rose-500/30 bg-rose-500/5 p-4 text-sm text-rose-300">
          {error}
        </p>
      </div>
    );
  }

  if (!project) {
    return <p className="text-sm text-zinc-500">Loading…</p>;
  }

  const isAnalyzing = project.status === "analyzing" || project.status === "created";

  return (
    <div className="space-y-8">
      <div className="space-y-3">
        <Link href="/" className="text-sm text-sky-400 hover:underline">
          ← Dashboard
        </Link>
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <div className="flex items-center gap-3">
              <h1 className="truncate text-2xl font-semibold tracking-tight text-zinc-50">
                {project.name}
              </h1>
              <StatusBadge status={project.status} />
            </div>
            <p className="mt-1 truncate text-xs text-zinc-500">
              {project.source_type === "git" ? "Git" : "ZIP"} · {project.source_ref}
            </p>
          </div>
          <div className="flex shrink-0 gap-2">
            {project.status === "completed" && (
              <>
                <Link
                  href={`/projects/${id}/explore`}
                  className="rounded-md border border-indigo-400/40 bg-indigo-500/10 px-3 py-1.5 text-sm text-indigo-200 transition hover:bg-indigo-500/20"
                >
                  Explore graph
                </Link>
                <a
                  href={reportUrl(id, "md")}
                  className="rounded-md border border-white/10 px-3 py-1.5 text-sm text-zinc-300 transition hover:border-white/20 hover:text-zinc-100"
                >
                  Report ↓
                </a>
              </>
            )}
            <button
              onClick={onReanalyze}
              className="rounded-md border border-white/10 px-3 py-1.5 text-sm text-zinc-300 transition hover:border-white/20 hover:text-zinc-100"
            >
              Re-analyse
            </button>
            <button
              onClick={onDelete}
              className="rounded-md border border-white/10 px-3 py-1.5 text-sm text-zinc-400 transition hover:border-rose-500/40 hover:text-rose-300"
            >
              Delete
            </button>
          </div>
        </div>
      </div>

      {project.status === "failed" && project.latest_run?.errors && (
        <p className="rounded-md border border-rose-500/30 bg-rose-500/5 p-4 text-sm text-rose-300">
          Analysis failed: {project.latest_run.errors}
        </p>
      )}

      {isAnalyzing && (
        <p className="rounded-md border border-amber-500/30 bg-amber-500/5 p-4 text-sm text-amber-200">
          Analysing repository… this page updates automatically.
        </p>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <Metric label="Files indexed" value={project.file_count} />
        <Metric label="Symbols" value={project.symbol_count} />
        <Metric label="Relationships" value={project.edge_count} />
        <Metric label="Routes" value={project.route_count} />
        <Metric label="Findings" value={project.finding_count} />
      </div>

      {languages.length > 0 && (
        <section className="rounded-xl border border-white/10 bg-white/[0.02] p-5">
          <h2 className="text-sm font-medium text-zinc-200">Language distribution</h2>
          <ul className="mt-3 flex flex-wrap gap-2">
            {languages.map(([lang, count]) => (
              <li
                key={lang}
                className="rounded-md border border-white/10 bg-white/5 px-2.5 py-1 text-xs text-zinc-300"
              >
                {lang} <span className="text-zinc-500">· {count}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {project.status === "completed" && (
        <section className="rounded-xl border border-white/10 bg-white/[0.02] p-5">
          <h2 className="text-sm font-medium text-zinc-200">AI summary</h2>
          <div className="mt-3">
            <AiSummary id={id} />
          </div>
        </section>
      )}

      <section className="rounded-xl border border-white/10 bg-white/[0.02] p-5">
        <h2 className="text-sm font-medium text-zinc-200">API routes</h2>
        <div className="mt-3">
          <RoutesPanel routes={routes} />
        </div>
      </section>

      <section className="rounded-xl border border-white/10 bg-white/[0.02] p-5">
        <h2 className="text-sm font-medium text-zinc-200">Findings</h2>
        <div className="mt-3">
          <FindingsPanel findings={findings} />
        </div>
      </section>

      <section className="rounded-xl border border-white/10 bg-white/[0.02] p-3">
        <h2 className="px-2 py-1 text-sm font-medium text-zinc-200">File explorer</h2>
        <div className="mt-2 max-h-[32rem] overflow-auto">
          <FileTree files={files} />
        </div>
      </section>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-xl border border-white/10 bg-white/[0.02] p-5">
      <div className="text-2xl font-semibold text-zinc-50 tabular-nums">{value}</div>
      <div className="mt-1 text-xs text-zinc-500">{label}</div>
    </div>
  );
}
