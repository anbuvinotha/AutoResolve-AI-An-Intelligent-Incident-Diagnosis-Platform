/** Incident and diagnosis API calls. */

import { apiRequest } from "@/api/client";
import type {
  Diagnosis,
  DiagnosisAccepted,
  DiagnosisListResponse,
  Incident,
  IncidentListResponse,
} from "@/api/types";

export async function listIncidents(opts?: {
  limit?: number;
  offset?: number;
  signal?: AbortSignal;
}): Promise<IncidentListResponse> {
  const limit = opts?.limit ?? 50;
  const offset = opts?.offset ?? 0;
  return apiRequest<IncidentListResponse>(
    `/api/v1/incidents?limit=${limit}&offset=${offset}`,
    { signal: opts?.signal },
  );
}

export async function getIncident(
  incidentId: string,
  opts?: { signal?: AbortSignal },
): Promise<Incident> {
  return apiRequest<Incident>(`/api/v1/incidents/${encodeURIComponent(incidentId)}`, {
    signal: opts?.signal,
  });
}

export async function queueDiagnosis(
  incidentId: string,
  opts?: { idempotencyKey?: string; signal?: AbortSignal },
): Promise<DiagnosisAccepted> {
  const headers: Record<string, string> = {};
  if (opts?.idempotencyKey) {
    headers["Idempotency-Key"] = opts.idempotencyKey;
  }
  return apiRequest<DiagnosisAccepted>(
    `/api/v1/incidents/${encodeURIComponent(incidentId)}/diagnosis`,
    { method: "POST", headers, signal: opts?.signal },
  );
}

export async function getDiagnosis(
  incidentId: string,
  diagnosisId: string,
  opts?: { signal?: AbortSignal },
): Promise<Diagnosis> {
  return apiRequest<Diagnosis>(
    `/api/v1/incidents/${encodeURIComponent(incidentId)}/diagnosis/${encodeURIComponent(diagnosisId)}`,
    { signal: opts?.signal },
  );
}

export async function listDiagnoses(
  incidentId: string,
  opts?: { limit?: number; signal?: AbortSignal },
): Promise<DiagnosisListResponse> {
  const limit = opts?.limit ?? 20;
  return apiRequest<DiagnosisListResponse>(
    `/api/v1/incidents/${encodeURIComponent(incidentId)}/diagnosis?limit=${limit}`,
    { signal: opts?.signal },
  );
}
