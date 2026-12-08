import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  getDiagnosis,
  getIncident,
  listDiagnoses,
  listIncidents,
  queueDiagnosis,
} from "@/api/incidents";
import { isTerminalDiagnosisStatus } from "@/lib/format";

export const incidentKeys = {
  all: ["incidents"] as const,
  list: (limit: number, offset: number) => [...incidentKeys.all, "list", limit, offset] as const,
  detail: (id: string) => [...incidentKeys.all, "detail", id] as const,
  diagnoses: (id: string) => [...incidentKeys.all, id, "diagnoses"] as const,
  diagnosis: (incidentId: string, diagnosisId: string) =>
    [...incidentKeys.all, incidentId, "diagnosis", diagnosisId] as const,
};

export function useIncidents(limit = 50, offset = 0) {
  return useQuery({
    queryKey: incidentKeys.list(limit, offset),
    queryFn: ({ signal }) => listIncidents({ limit, offset, signal }),
  });
}

export function useIncident(incidentId: string) {
  return useQuery({
    queryKey: incidentKeys.detail(incidentId),
    queryFn: ({ signal }) => getIncident(incidentId, { signal }),
    enabled: Boolean(incidentId),
  });
}

export function useDiagnoses(incidentId: string) {
  return useQuery({
    queryKey: incidentKeys.diagnoses(incidentId),
    queryFn: ({ signal }) => listDiagnoses(incidentId, { signal }),
    enabled: Boolean(incidentId),
    refetchInterval: (query) => {
      const items = query.state.data?.items ?? [];
      const pending = items.some((d) => !isTerminalDiagnosisStatus(d.status));
      return pending ? 1500 : false;
    },
  });
}

export function useDiagnosis(incidentId: string, diagnosisId: string | null) {
  return useQuery({
    queryKey: incidentKeys.diagnosis(incidentId, diagnosisId ?? ""),
    queryFn: ({ signal }) => {
      if (!diagnosisId) {
        throw new Error("diagnosisId is required");
      }
      return getDiagnosis(incidentId, diagnosisId, { signal });
    },
    enabled: Boolean(incidentId && diagnosisId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (!status || isTerminalDiagnosisStatus(status)) return false;
      return 1200;
    },
  });
}

export function useQueueDiagnosis(incidentId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () =>
      queueDiagnosis(incidentId, {
        idempotencyKey:
          typeof crypto !== "undefined" && "randomUUID" in crypto
            ? crypto.randomUUID()
            : `diag-${Date.now()}`,
      }),
    onSuccess: async (accepted) => {
      await queryClient.invalidateQueries({ queryKey: incidentKeys.diagnoses(incidentId) });
      await queryClient.invalidateQueries({
        queryKey: incidentKeys.diagnosis(incidentId, accepted.diagnosis_id),
      });
    },
  });
}
