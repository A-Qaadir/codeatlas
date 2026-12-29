/**
 * Typed client for the CodeAtlas backend API.
 *
 * The base URL comes from NEXT_PUBLIC_API_URL (see .env.local.example) and
 * defaults to the local FastAPI dev server.
 */

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface HealthResponse {
  status: string;
  app: string;
  environment: string;
  version: string;
  database: string;
}

export interface LatestRun {
  id: number;
  status: string;
  started_at: string | null;
  finished_at: string | null;
  errors: string | null;
}

export interface ProjectDetail {
  id: number;
  name: string;
  source_type: "git" | "zip";
  source_ref: string;
  status: string;
  created_at: string;
  file_count: number;
  symbol_count: number;
  edge_count: number;
  finding_count: number;
  latest_run: LatestRun | null;
}

export interface ProjectStatus {
  project_id: number;
  status: string;
  file_count: number;
  symbol_count: number;
  edge_count: number;
  finding_count: number;
  latest_run: LatestRun | null;
}

export interface RepoFile {
  id: number;
  path: string;
  language: string | null;
  size: number;
}

export interface Finding {
  id: number;
  category: string;
  severity: string;
  evidence: Record<string, unknown>;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    cache: "no-store",
    ...init,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      /* non-JSON error body */
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export function fetchHealth(signal?: AbortSignal): Promise<HealthResponse> {
  return request<HealthResponse>("/api/health", { signal });
}

export function listProjects(signal?: AbortSignal): Promise<ProjectDetail[]> {
  return request<ProjectDetail[]>("/api/projects", { signal });
}

export function getProject(id: number, signal?: AbortSignal): Promise<ProjectDetail> {
  return request<ProjectDetail>(`/api/projects/${id}`, { signal });
}

export function getProjectStatus(id: number, signal?: AbortSignal): Promise<ProjectStatus> {
  return request<ProjectStatus>(`/api/projects/${id}/status`, { signal });
}

export function listFiles(id: number, signal?: AbortSignal): Promise<RepoFile[]> {
  return request<RepoFile[]>(`/api/projects/${id}/files`, { signal });
}

export function importGit(url: string, name?: string): Promise<ProjectDetail> {
  return request<ProjectDetail>("/api/projects/git", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, name: name || null }),
  });
}

export function importZip(file: File, name?: string): Promise<ProjectDetail> {
  const form = new FormData();
  form.append("file", file);
  if (name) form.append("name", name);
  return request<ProjectDetail>("/api/projects/zip", {
    method: "POST",
    body: form,
  });
}

export function deleteProject(id: number): Promise<void> {
  return request<void>(`/api/projects/${id}`, { method: "DELETE" });
}

export function listFindings(id: number, signal?: AbortSignal): Promise<Finding[]> {
  return request<Finding[]>(`/api/projects/${id}/findings`, { signal });
}

export function reanalyzeProject(id: number): Promise<ProjectDetail> {
  return request<ProjectDetail>(`/api/projects/${id}/reanalyze`, { method: "POST" });
}
