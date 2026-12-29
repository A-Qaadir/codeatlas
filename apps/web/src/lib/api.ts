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
  route_count: number;
  finding_count: number;
  latest_run: LatestRun | null;
}

export interface ProjectStatus {
  project_id: number;
  status: string;
  file_count: number;
  symbol_count: number;
  edge_count: number;
  route_count: number;
  finding_count: number;
  latest_run: LatestRun | null;
}

export interface RouteInfo {
  id: number;
  method: string;
  path: string;
  framework: string | null;
  line: number | null;
  file: string;
  handler: string | null;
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

export interface GraphNode {
  id: number;
  path: string;
  language: string | null;
}

export interface GraphEdge {
  source: number;
  target: number;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface DepItem {
  id: number;
  path: string | null;
}

export interface DependencyInfo {
  file_id: number;
  dependencies: DepItem[];
  dependents: DepItem[];
  external: string[];
}

export interface FileContent {
  id: number;
  path: string;
  language: string | null;
  content: string;
  truncated: boolean;
  lines: number;
}

export interface Symbol {
  id: number;
  file_id: number;
  path: string;
  kind: string;
  name: string;
  qualified_name: string;
  start_line: number;
  end_line: number;
}

export interface SearchResult {
  files: GraphNode[];
  symbols: Symbol[];
}

export interface SummaryInfo {
  enabled: boolean;
  provider: string | null;
  summary: string | null;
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

export function getGraph(id: number, signal?: AbortSignal): Promise<GraphData> {
  return request<GraphData>(`/api/projects/${id}/graph`, { signal });
}

export function getDependencies(
  id: number,
  fileId: number,
  signal?: AbortSignal,
): Promise<DependencyInfo> {
  return request<DependencyInfo>(
    `/api/projects/${id}/files/${fileId}/dependencies`,
    { signal },
  );
}

export function getFileContent(
  id: number,
  fileId: number,
  signal?: AbortSignal,
): Promise<FileContent> {
  return request<FileContent>(`/api/projects/${id}/files/${fileId}/content`, {
    signal,
  });
}

export function listSymbols(
  id: number,
  fileId?: number,
  signal?: AbortSignal,
): Promise<Symbol[]> {
  const qs = fileId !== undefined ? `?file_id=${fileId}` : "";
  return request<Symbol[]>(`/api/projects/${id}/symbols${qs}`, { signal });
}

export function searchCode(
  id: number,
  q: string,
  signal?: AbortSignal,
): Promise<SearchResult> {
  return request<SearchResult>(
    `/api/projects/${id}/search?q=${encodeURIComponent(q)}`,
    { signal },
  );
}

export function listRoutes(id: number, signal?: AbortSignal): Promise<RouteInfo[]> {
  return request<RouteInfo[]>(`/api/projects/${id}/routes`, { signal });
}

/** Absolute URL for the analysis report (for download / open-in-tab). */
export function reportUrl(id: number, format: "json" | "md"): string {
  return `${API_BASE_URL}/api/projects/${id}/report?format=${format}`;
}

/** Optional AI summary; returns enabled=false when no AI provider is configured. */
export function getSummary(id: number, signal?: AbortSignal): Promise<SummaryInfo> {
  return request<SummaryInfo>(`/api/projects/${id}/summary`, { signal });
}

export function reanalyzeProject(id: number): Promise<ProjectDetail> {
  return request<ProjectDetail>(`/api/projects/${id}/reanalyze`, { method: "POST" });
}
