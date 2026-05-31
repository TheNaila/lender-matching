import type { Application, ApplicationPayload, Lender, MatchResult, UnderwritingRun } from "./types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers ?? {}) },
    ...options,
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || response.statusText);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export const api = {
  listApplications: () => request<Application[]>("/applications"),
  createApplication: (payload: ApplicationPayload) =>
    request<Application>("/applications", { method: "POST", body: JSON.stringify(payload) }),
  getApplication: (id: string) => request<Application>(`/applications/${id}`),
  listLenders: () => request<Lender[]>("/lenders"),
  updateLender: (lender: Lender) =>
    request<Lender>(`/lenders/${lender.id}`, { method: "PUT", body: JSON.stringify(lender) }),
  createRun: (applicationId: string) =>
    request<UnderwritingRun>("/underwriting-runs", {
      method: "POST",
      body: JSON.stringify({ application_id: applicationId }),
    }),
  getRun: (runId: string) => request<UnderwritingRun>(`/underwriting-runs/${runId}`),
  getResults: (runId: string) => request<MatchResult[]>(`/underwriting-runs/${runId}/results`),
};
