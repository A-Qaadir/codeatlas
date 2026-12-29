export default function SettingsPage() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold tracking-tight text-zinc-50">
        Settings
      </h1>
      <p className="max-w-2xl text-sm text-zinc-400">
        Analysis limits, privacy controls and the optional AI provider
        configuration live here. AI is never required — the core platform works
        with no provider configured. Configured here in phase 7.
      </p>
      <div className="inline-flex rounded-md border border-white/10 bg-white/[0.02] px-3 py-1.5 text-xs text-zinc-500">
        Coming later
      </div>
    </div>
  );
}
