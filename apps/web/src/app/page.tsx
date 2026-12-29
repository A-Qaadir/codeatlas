import Link from "next/link";

import { BackendStatus } from "@/components/backend-status";
import { ProjectsList } from "@/components/projects-list";

export default function DashboardPage() {
  return (
    <div className="space-y-8">
      <section className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-zinc-50">
            Project dashboard
          </h1>
          <p className="mt-2 max-w-2xl text-sm text-zinc-400">
            Import a repository and CodeAtlas builds an explorable map of its
            architecture. Analysis runs locally and never executes the code it
            inspects.
          </p>
        </div>
        <Link
          href="/add"
          className="shrink-0 rounded-md bg-sky-500/90 px-3.5 py-2 text-sm font-medium text-zinc-950 transition hover:bg-sky-400"
        >
          Add repository
        </Link>
      </section>

      <BackendStatus />

      <section className="space-y-4">
        <h2 className="text-sm font-medium text-zinc-300">Your projects</h2>
        <ProjectsList />
      </section>
    </div>
  );
}
