import type { Overview, RecordsResponse, UniversityOption } from "./types";

async function get<T>(path: string): Promise<T> {
  const res = await fetch(path);
  if (!res.ok) throw new Error(`API ${res.status}: ${path}`);
  return res.json();
}

export const fetchOverview = () => get<Overview>("/api/stats/overview");

export const fetchRecords = (params: URLSearchParams) =>
  get<RecordsResponse>(`/api/records?${params}`);

export const fetchUniversities = () =>
  get<{ items: UniversityOption[] }>("/api/universities");
