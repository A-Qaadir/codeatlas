"use client";

import { useEffect, useState } from "react";

import { API_BASE_URL, fetchHealth, type HealthResponse } from "@/lib/api";

type State =
  | { kind: "loading" }
  | { kind: "ok"; data: HealthResponse }
  | { kind: "error"; message: string };

/**
 * Live backend connectivity probe. Proves the frontend can reach the FastAPI
 * service end-to-end (phase 1 acceptance criterion).
 */
export function BackendStatus() {
  const [state, setState] = useState<State>({ kind: "loading" });

  async function check() {
    setState({ kind: "loading" });
    const controller = new AbortController();
    try {
      const data = await fetchHealth(controller.signal);
      setState({ kind: "ok", data });
    } catch (err) {
      setState({
        kind: "error",
        message: err instanceof Error ? err.message : "Unknown error",
      });
    }
  }

  useEffect(() => {
    check();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const dotColor =
    state.kind === "ok"
      ? "bg-emerald-400"
      : state.kind === "error"
        ? "bg-rose-400"
        : "bg-amber-400 animate-pulse";

  return (
    <div className="rounded-xl border border-white/10 bg-white/[0.02] p-5">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className={`h-2.5 w-2.5 rounded-full ${dotColor}`} />
          <h2 className="text-sm font-medium text-zinc-200">Backend connection</h2>
        </div>
        <button
          onClick={check}
          className="rounded-md border border-white/10 px-2.5 py-1 text-xs text-zinc-400 transition hover:border-white/20 hover:text-zinc-200"
        >
          Recheck
        </button>
      </div>

      <div className="mt-4 text-sm">
        {state.kind === "loading" && (
          <p className="text-zinc-400">Contacting {API_BASE_URL} …</p>
        )}

        {state.kind === "ok" && (
          <dl className="grid grid-cols-2 gap-x-6 gap-y-2 text-zinc-300">
            <Field label="Status" value={state.data.status} good />
            <Field label="Database" value={state.data.database} good={state.data.database === "ok"} />
            <Field label="Service" value={state.data.app} />
            <Field label="Version" value={`v${state.data.version}`} />
            <Field label="Environment" value={state.data.environment} />
          </dl>
        )}

        {state.kind === "error" && (
          <div className="space-y-2">
            <p className="text-rose-300">Could not reach the backend.</p>
            <p className="font-mono text-xs text-zinc-500">{state.message}</p>
            <p className="text-xs text-zinc-500">
              Start it with{" "}
              <code className="rounded bg-white/5 px-1 py-0.5 text-zinc-300">
                uvicorn app.main:app --reload --port 8000
              </code>{" "}
              in <span className="text-zinc-300">apps/api</span>.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

function Field({
  label,
  value,
  good,
}: {
  label: string;
  value: string;
  good?: boolean;
}) {
  return (
    <div className="flex items-center justify-between gap-4 border-b border-white/5 pb-1">
      <dt className="text-zinc-500">{label}</dt>
      <dd className={`font-mono text-xs ${good ? "text-emerald-300" : "text-zinc-300"}`}>
        {value}
      </dd>
    </div>
  );
}
