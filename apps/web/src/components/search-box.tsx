"use client";

import { useEffect, useRef, useState } from "react";

import { searchCode, type SearchResult } from "@/lib/api";
import type { Focus } from "@/components/detail-panel";

export function SearchBox({
  projectId,
  onPick,
}: {
  projectId: number;
  onPick: (fileId: number, focus: Focus | null) => void;
}) {
  const [q, setQ] = useState("");
  const [results, setResults] = useState<SearchResult | null>(null);
  const [open, setOpen] = useState(false);
  const boxRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const term = q.trim();
    if (term.length < 2) {
      setResults(null);
      return;
    }
    const ac = new AbortController();
    const t = setTimeout(() => {
      searchCode(projectId, term, ac.signal)
        .then((r) => {
          setResults(r);
          setOpen(true);
        })
        .catch(() => {});
    }, 220);
    return () => {
      clearTimeout(t);
      ac.abort();
    };
  }, [q, projectId]);

  useEffect(() => {
    const onDoc = (e: MouseEvent) => {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onDoc);
    return () => document.removeEventListener("mousedown", onDoc);
  }, []);

  const total = (results?.files.length ?? 0) + (results?.symbols.length ?? 0);

  return (
    <div ref={boxRef} className="relative w-full max-w-md">
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        onFocus={() => results && setOpen(true)}
        placeholder="Search files and symbols…"
        className="w-full rounded-lg border border-white/10 bg-white/[0.03] px-3 py-1.5 text-sm text-zinc-200 placeholder:text-zinc-600 focus:border-indigo-400/40 focus:outline-none"
      />
      {open && results && (
        <div className="absolute z-20 mt-1 max-h-96 w-full overflow-auto rounded-lg border border-white/10 bg-zinc-900 shadow-xl">
          {total === 0 && (
            <p className="px-3 py-2 text-xs text-zinc-500">No matches.</p>
          )}
          {results.files.length > 0 && (
            <Group label="Files">
              {results.files.map((f) => (
                <button
                  key={`f${f.id}`}
                  onClick={() => {
                    onPick(f.id, null);
                    setOpen(false);
                  }}
                  className="block w-full truncate px-3 py-1 text-left font-mono text-xs text-zinc-300 hover:bg-white/5"
                  title={f.path}
                >
                  {f.path}
                </button>
              ))}
            </Group>
          )}
          {results.symbols.length > 0 && (
            <Group label="Symbols">
              {results.symbols.map((s) => (
                <button
                  key={`s${s.id}`}
                  onClick={() => {
                    onPick(s.file_id, { start: s.start_line, end: s.end_line });
                    setOpen(false);
                  }}
                  className="flex w-full items-center gap-2 px-3 py-1 text-left text-xs hover:bg-white/5"
                  title={`${s.qualified_name} — ${s.path}`}
                >
                  <span className="rounded bg-white/5 px-1 text-[10px] text-zinc-400">
                    {s.kind}
                  </span>
                  <span className="font-mono text-zinc-200">{s.name}</span>
                  <span className="ml-auto truncate font-mono text-zinc-600">{s.path}</span>
                </button>
              ))}
            </Group>
          )}
        </div>
      )}
    </div>
  );
}

function Group({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="border-b border-white/5 last:border-0">
      <p className="px-3 py-1 text-[10px] font-semibold uppercase tracking-wide text-zinc-500">
        {label}
      </p>
      {children}
    </div>
  );
}
