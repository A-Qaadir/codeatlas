"use client";

import { useEffect, useState } from "react";

import { SourceView } from "@/components/source-view";
import {
  getDependencies,
  getFileContent,
  listSymbols,
  type DependencyInfo,
  type FileContent,
  type Symbol,
} from "@/lib/api";

const KIND_STYLES: Record<string, string> = {
  class: "bg-indigo-500/15 text-indigo-300",
  function: "bg-emerald-500/15 text-emerald-300",
  method: "bg-emerald-500/15 text-emerald-300",
  variable: "bg-zinc-500/15 text-zinc-300",
  import: "bg-sky-500/15 text-sky-300",
  export: "bg-sky-500/15 text-sky-300",
};

export interface Focus {
  start: number;
  end: number;
}

export function DetailPanel({
  projectId,
  fileId,
  externalFocus,
  onSelectFile,
}: {
  projectId: number;
  fileId: number;
  externalFocus: Focus | null;
  onSelectFile: (fileId: number) => void;
}) {
  const [content, setContent] = useState<FileContent | null>(null);
  const [symbols, setSymbols] = useState<Symbol[]>([]);
  const [deps, setDeps] = useState<DependencyInfo | null>(null);
  const [active, setActive] = useState<Focus | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const ac = new AbortController();
    setContent(null);
    setDeps(null);
    setSymbols([]);
    setActive(null);
    Promise.all([
      getFileContent(projectId, fileId, ac.signal),
      listSymbols(projectId, fileId, ac.signal),
      getDependencies(projectId, fileId, ac.signal),
    ])
      .then(([c, s, d]) => {
        setContent(c);
        setSymbols(s);
        setDeps(d);
        setError(null);
      })
      .catch((e) => {
        if (!ac.signal.aborted) setError(e instanceof Error ? e.message : "Load failed");
      });
    return () => ac.abort();
  }, [projectId, fileId]);

  useEffect(() => {
    if (externalFocus) setActive(externalFocus);
  }, [externalFocus]);

  if (error) {
    return <p className="p-4 text-sm text-rose-300">{error}</p>;
  }
  if (!content) {
    return <p className="p-4 text-sm text-zinc-500">Loading…</p>;
  }

  return (
    <div className="flex h-full min-h-0 flex-col">
      <header className="border-b border-white/10 px-4 py-2">
        <p className="truncate font-mono text-sm text-zinc-200" title={content.path}>
          {content.path}
        </p>
        <p className="text-xs text-zinc-500">
          {content.language ?? "unknown"} · {content.lines} lines
          {content.truncated ? " · truncated" : ""}
        </p>
      </header>

      <div className="grid min-h-0 flex-1 grid-rows-[auto_1fr] gap-3 p-4 lg:grid-cols-[260px_1fr] lg:grid-rows-1">
        <aside className="flex min-h-0 flex-col gap-4 overflow-auto lg:pr-2">
          <section>
            <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-zinc-400">
              Symbols ({symbols.length})
            </h3>
            {symbols.length === 0 ? (
              <p className="text-xs text-zinc-600">None extracted.</p>
            ) : (
              <ul className="space-y-0.5">
                {symbols.map((s) => (
                  <li key={s.id}>
                    <button
                      onClick={() => setActive({ start: s.start_line, end: s.end_line })}
                      className={`flex w-full items-center gap-2 rounded px-1.5 py-1 text-left text-xs hover:bg-white/5 ${
                        active?.start === s.start_line ? "bg-white/5" : ""
                      }`}
                    >
                      <span className={`rounded px-1 text-[10px] ${KIND_STYLES[s.kind] ?? "bg-zinc-500/15 text-zinc-300"}`}>
                        {s.kind}
                      </span>
                      <span className="truncate font-mono text-zinc-300">{s.name}</span>
                      <span className="ml-auto text-zinc-600">{s.start_line}</span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {deps && (
            <section className="space-y-3 text-xs">
              <DepList
                title={`Imports (${deps.dependencies.length})`}
                items={deps.dependencies.map((d) => ({ id: d.id, label: d.path ?? String(d.id) }))}
                onPick={onSelectFile}
              />
              <DepList
                title={`Imported by (${deps.dependents.length})`}
                items={deps.dependents.map((d) => ({ id: d.id, label: d.path ?? String(d.id) }))}
                onPick={onSelectFile}
              />
              <div>
                <h3 className="mb-1 font-semibold uppercase tracking-wide text-zinc-400">
                  External ({deps.external.length})
                </h3>
                <div className="flex flex-wrap gap-1">
                  {deps.external.map((e) => (
                    <span key={e} className="rounded bg-white/5 px-1.5 py-0.5 font-mono text-zinc-400">
                      {e}
                    </span>
                  ))}
                </div>
              </div>
            </section>
          )}
        </aside>

        <div className="min-h-0">
          <SourceView
            content={content.content}
            highlightStart={active?.start}
            highlightEnd={active?.end}
            scrollToLine={active?.start}
          />
        </div>
      </div>
    </div>
  );
}

function DepList({
  title,
  items,
  onPick,
}: {
  title: string;
  items: { id: number; label: string }[];
  onPick: (fileId: number) => void;
}) {
  return (
    <div>
      <h3 className="mb-1 font-semibold uppercase tracking-wide text-zinc-400">{title}</h3>
      {items.length === 0 ? (
        <p className="text-zinc-600">None.</p>
      ) : (
        <ul className="space-y-0.5">
          {items.map((it) => (
            <li key={`${title}-${it.id}`}>
              <button
                onClick={() => onPick(it.id)}
                className="block w-full truncate rounded px-1.5 py-0.5 text-left font-mono text-zinc-400 hover:bg-white/5 hover:text-zinc-200"
                title={it.label}
              >
                {it.label}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
