import type { Finding } from "@/lib/api";

const CATEGORY_LABELS: Record<string, string> = {
  circular_dependency: "Circular dependency",
  highly_connected: "Highly connected module",
  secret: "Likely secret (skipped)",
  parse_error: "Parse issue",
  limit: "Analysis limit reached",
};

const SEVERITY_STYLES: Record<string, string> = {
  error: "border-rose-500/30 text-rose-300",
  warning: "border-amber-500/30 text-amber-300",
  info: "border-zinc-500/30 text-zinc-400",
};

function summarize(f: Finding): string {
  const e = f.evidence ?? {};
  switch (f.category) {
    case "circular_dependency": {
      const files = (e.files as string[]) ?? [];
      return files.length ? [...files, files[0]].join(" → ") : "cycle";
    }
    case "highly_connected":
      return `${e.path} — fan-in ${e.fan_in}, fan-out ${e.fan_out}`;
    case "secret":
    case "parse_error":
      return String(e.path ?? "");
    case "limit":
      return Array.isArray(e.notes) ? (e.notes as string[]).join("; ") : "limit reached";
    default:
      return JSON.stringify(e);
  }
}

export function FindingsPanel({ findings }: { findings: Finding[] }) {
  if (findings.length === 0) {
    return (
      <p className="px-2 py-3 text-sm text-zinc-500">
        No findings — no circular dependencies, hubs, skipped secrets or parse issues.
      </p>
    );
  }

  return (
    <ul className="space-y-2">
      {findings.map((f) => (
        <li
          key={f.id}
          className={`rounded-lg border bg-white/[0.02] px-3 py-2 ${
            SEVERITY_STYLES[f.severity] ?? SEVERITY_STYLES.info
          }`}
        >
          <div className="flex items-center justify-between gap-3">
            <span className="text-sm font-medium">
              {CATEGORY_LABELS[f.category] ?? f.category}
            </span>
            <span className="text-[11px] uppercase tracking-wide opacity-70">
              {f.severity}
            </span>
          </div>
          <p className="mt-0.5 break-words font-mono text-xs text-zinc-400">
            {summarize(f)}
          </p>
        </li>
      ))}
    </ul>
  );
}
