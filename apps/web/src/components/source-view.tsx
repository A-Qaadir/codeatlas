"use client";

import { useEffect, useRef } from "react";

export function SourceView({
  content,
  highlightStart,
  highlightEnd,
  scrollToLine,
}: {
  content: string;
  highlightStart?: number;
  highlightEnd?: number;
  scrollToLine?: number;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const lines = content.replace(/\n$/, "").split("\n");

  useEffect(() => {
    if (!scrollToLine || !containerRef.current) return;
    const el = containerRef.current.querySelector(`[data-line="${scrollToLine}"]`);
    el?.scrollIntoView({ block: "center" });
  }, [scrollToLine, content]);

  return (
    <div
      ref={containerRef}
      className="h-full overflow-auto rounded-lg border border-white/10 bg-black/30 font-mono text-xs leading-relaxed"
    >
      <table className="w-full border-collapse">
        <tbody>
          {lines.map((line, i) => {
            const n = i + 1;
            const hot =
              highlightStart !== undefined &&
              highlightEnd !== undefined &&
              n >= highlightStart &&
              n <= highlightEnd;
            return (
              <tr
                key={n}
                data-line={n}
                className={hot ? "bg-indigo-500/15" : undefined}
              >
                <td className="select-none border-r border-white/10 px-3 text-right align-top text-zinc-600">
                  {n}
                </td>
                <td className="whitespace-pre px-3 text-zinc-300">
                  {line || " "}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
