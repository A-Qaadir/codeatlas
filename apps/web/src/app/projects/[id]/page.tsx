import { Suspense } from "react";

import { ProjectView } from "@/components/project-view";

async function Resolver({ params }: { params: PageProps<"/projects/[id]">["params"] }) {
  const { id } = await params;
  return <ProjectView id={Number(id)} />;
}

export default function ProjectPage({ params }: PageProps<"/projects/[id]">) {
  return (
    <Suspense fallback={<p className="text-sm text-zinc-500">Loading…</p>}>
      <Resolver params={params} />
    </Suspense>
  );
}
