"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { importGit, importZip } from "@/lib/api";

type Mode = "git" | "zip";

export default function AddRepositoryPage() {
  const router = useRouter();
  const [mode, setMode] = useState<Mode>("git");
  const [url, setUrl] = useState("");
  const [name, setName] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const project =
        mode === "git"
          ? await importGit(url.trim(), name.trim() || undefined)
          : await importZip(file as File, name.trim() || undefined);
      router.push(`/projects/${project.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Import failed");
      setSubmitting(false);
    }
  }

  const canSubmit = mode === "git" ? url.trim().length > 0 : file !== null;

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-zinc-50">
          Add repository
        </h1>
        <p className="mt-2 text-sm text-zinc-400">
          Import a public HTTPS Git repository or upload a ZIP archive. CodeAtlas
          validates the input, extracts files safely, and never runs the code.
        </p>
      </div>

      <div className="flex gap-1 rounded-lg border border-white/10 bg-white/[0.02] p-1">
        {(["git", "zip"] as Mode[]).map((m) => (
          <button
            key={m}
            onClick={() => setMode(m)}
            className={`flex-1 rounded-md px-3 py-1.5 text-sm font-medium transition ${
              mode === m
                ? "bg-white/10 text-zinc-100"
                : "text-zinc-400 hover:text-zinc-200"
            }`}
          >
            {m === "git" ? "Git URL" : "ZIP upload"}
          </button>
        ))}
      </div>

      <form onSubmit={onSubmit} className="space-y-4">
        {mode === "git" ? (
          <label className="block">
            <span className="text-sm text-zinc-300">Repository URL</span>
            <input
              type="url"
              required
              placeholder="https://github.com/owner/repo.git"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              className="mt-1 w-full rounded-md border border-white/10 bg-zinc-900 px-3 py-2 text-sm text-zinc-100 outline-none placeholder:text-zinc-600 focus:border-sky-500/50"
            />
            <span className="mt-1 block text-xs text-zinc-500">
              HTTPS only. Private/local addresses are rejected.
            </span>
          </label>
        ) : (
          <label className="block">
            <span className="text-sm text-zinc-300">ZIP archive</span>
            <input
              type="file"
              accept=".zip,application/zip"
              required
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="mt-1 w-full rounded-md border border-white/10 bg-zinc-900 px-3 py-2 text-sm text-zinc-300 file:mr-3 file:rounded file:border-0 file:bg-white/10 file:px-3 file:py-1 file:text-zinc-200"
            />
          </label>
        )}

        <label className="block">
          <span className="text-sm text-zinc-300">
            Project name <span className="text-zinc-600">(optional)</span>
          </span>
          <input
            type="text"
            placeholder="Auto-derived if left blank"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="mt-1 w-full rounded-md border border-white/10 bg-zinc-900 px-3 py-2 text-sm text-zinc-100 outline-none placeholder:text-zinc-600 focus:border-sky-500/50"
          />
        </label>

        {error && (
          <p className="rounded-md border border-rose-500/30 bg-rose-500/5 p-3 text-sm text-rose-300">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={!canSubmit || submitting}
          className="w-full rounded-md bg-sky-500/90 px-3.5 py-2 text-sm font-medium text-zinc-950 transition hover:bg-sky-400 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {submitting ? "Importing…" : "Import & analyse"}
        </button>
      </form>
    </div>
  );
}
