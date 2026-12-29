const STYLES: Record<string, string> = {
  completed: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  analyzing: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  created: "bg-sky-500/15 text-sky-300 border-sky-500/30",
  failed: "bg-rose-500/15 text-rose-300 border-rose-500/30",
};

export function StatusBadge({ status }: { status: string }) {
  const style = STYLES[status] ?? "bg-zinc-500/15 text-zinc-300 border-zinc-500/30";
  const pulse = status === "analyzing" ? "animate-pulse" : "";
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium ${style} ${pulse}`}
    >
      {status}
    </span>
  );
}
