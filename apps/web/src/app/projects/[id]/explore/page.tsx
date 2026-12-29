import { Suspense } from "react";

import { GraphExplorer } from "@/components/graph-explorer";

async function Resolver({
  params,
}: {
  params: PageProps<"/projects/[id]/explore">["params"];
}) {
  const { id } = await params;
  return <GraphExplorer id={Number(id)} />;
}

export default function ExplorePage({ params }: PageProps<"/projects/[id]/explore">) {
  return (
    <Suspense fallback={<p className="text-sm text-zinc-500">Loading…</p>}>
      <Resolver params={params} />
    </Suspense>
  );
}
