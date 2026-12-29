import Link from "next/link";

import { BackendStatus } from "@/components/backend-status";

export default function DashboardPage() {
  return (
    <div className="space-y-8">
      <section>
        <h1 className="text-2xl font-semibold tracking-tight text-zinc-50">
          Project dashboard
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-zinc-400">
          CodeAtlas analyses a repository and builds an explorable map of its
          architecture — files, symbols, imports and dependency graphs. Core
          analysis runs locally and never executes the code it inspects.
        </p>
      </section>

      <div className="grid gap-6 md:grid-cols-2">
        <BackendStatus />

        <div className="rounded-xl border border-white/10 bg-white/[0.02] p-5">
          <h2 className="text-sm font-medium text-zinc-200">Your projects</h2>
          <div className="mt-6 flex flex-col items-center justify-center gap-3 py-6 text-center">
            <p className="text-sm text-zinc-400">No repositories analysed yet.</p>
            <Link
              href="/add"
              className="rounded-md bg-sky-500/90 px-3.5 py-2 text-sm font-medium text-zinc-950 transition hover:bg-sky-400"
            >
              Add a repository
            </Link>
          </div>
        </div>
      </div>

      <section className="rounded-xl border border-white/10 bg-white/[0.02] p-5">
        <h2 className="text-sm font-medium text-zinc-200">Build status</h2>
        <p className="mt-2 text-sm text-zinc-400">
          Phase 1 — Foundation. Frontend, backend, database and the typed API
          contract are wired together. Repository intake arrives in phase 2.
        </p>
      </section>
    </div>
  );
}
