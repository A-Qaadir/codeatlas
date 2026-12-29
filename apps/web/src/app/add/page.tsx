export default function AddRepositoryPage() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold tracking-tight text-zinc-50">
        Add repository
      </h1>
      <p className="max-w-2xl text-sm text-zinc-400">
        Import a public HTTPS Git repository or upload a ZIP archive. This screen
        is implemented in phase 2 (repository intake), where inputs are validated
        and files are safely discovered without executing any repository code.
      </p>
      <div className="inline-flex rounded-md border border-white/10 bg-white/[0.02] px-3 py-1.5 text-xs text-zinc-500">
        Coming in phase 2
      </div>
    </div>
  );
}
