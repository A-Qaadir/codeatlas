import type { RouteInfo } from "@/lib/api";

const METHOD_STYLES: Record<string, string> = {
  GET: "bg-emerald-500/15 text-emerald-300",
  POST: "bg-sky-500/15 text-sky-300",
  PUT: "bg-amber-500/15 text-amber-300",
  PATCH: "bg-violet-500/15 text-violet-300",
  DELETE: "bg-rose-500/15 text-rose-300",
  "*": "bg-zinc-500/15 text-zinc-300",
};

export function RoutesPanel({ routes }: { routes: RouteInfo[] }) {
  if (routes.length === 0) {
    return (
      <p className="px-2 py-3 text-sm text-zinc-500">
        No API routes detected (FastAPI, Flask, Express or Next.js).
      </p>
    );
  }

  return (
    <ul className="divide-y divide-white/5">
      {routes.map((r) => (
        <li key={r.id} className="flex items-center gap-3 py-1.5 text-sm">
          <span
            className={`w-16 shrink-0 rounded px-1.5 py-0.5 text-center text-[11px] font-semibold ${
              METHOD_STYLES[r.method] ?? METHOD_STYLES["*"]
            }`}
          >
            {r.method}
          </span>
          <span className="truncate font-mono text-zinc-200">{r.path}</span>
          <span className="ml-auto flex shrink-0 items-center gap-2 text-xs text-zinc-500">
            {r.framework && (
              <span className="rounded bg-white/5 px-1.5 py-0.5">{r.framework}</span>
            )}
            <span className="hidden truncate font-mono sm:inline" title={r.file}>
              {r.file}
            </span>
          </span>
        </li>
      ))}
    </ul>
  );
}
