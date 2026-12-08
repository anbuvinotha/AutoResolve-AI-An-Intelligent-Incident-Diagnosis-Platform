import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiError } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Panel } from "@/components/ui/Panel";
import { DiagnosisPanel } from "@/features/diagnosis/DiagnosisPanel";
import {
  useDiagnoses,
  useDiagnosis,
  useIncident,
  useQueueDiagnosis,
} from "@/features/incidents/hooks";
import { severityTone } from "@/lib/format";

function severityBadgeTone(severity: string | null | undefined) {
  const tone = severityTone(severity);
  if (tone === "danger") return "danger" as const;
  if (tone === "warn") return "warn" as const;
  if (tone === "ok") return "ok" as const;
  return "neutral" as const;
}

export function IncidentDetailPage() {
  const { incidentId = "" } = useParams();
  const incidentQuery = useIncident(incidentId);
  const diagnosesQuery = useDiagnoses(incidentId);
  const queueMutation = useQueueDiagnosis(incidentId);
  const [selectedDiagnosisId, setSelectedDiagnosisId] = useState<string | null>(null);

  useEffect(() => {
    const items = diagnosesQuery.data?.items ?? [];
    if (!selectedDiagnosisId && items[0]) {
      setSelectedDiagnosisId(items[0].diagnosis_id);
    }
  }, [diagnosesQuery.data, selectedDiagnosisId]);

  useEffect(() => {
    if (queueMutation.data?.diagnosis_id) {
      setSelectedDiagnosisId(queueMutation.data.diagnosis_id);
    }
  }, [queueMutation.data]);

  const diagnosisQuery = useDiagnosis(incidentId, selectedDiagnosisId);

  if (incidentQuery.isLoading) {
    return <p className="text-sm text-ink-muted">Loading incident…</p>;
  }

  if (incidentQuery.isError || !incidentQuery.data) {
    const err = incidentQuery.error;
    return (
      <div className="space-y-3">
        <Link to="/incidents" className="text-sm text-signal hover:underline">
          ← Back to incidents
        </Link>
        <p className="text-signal-danger">
          {err instanceof ApiError ? err.message : "Incident not found"}
        </p>
      </div>
    );
  }

  const incident = incidentQuery.data;
  const diagnoses = diagnosesQuery.data?.items ?? [];
  const selectedFromList = diagnoses.find((d) => d.diagnosis_id === selectedDiagnosisId);
  const activeDiagnosis = diagnosisQuery.data ?? selectedFromList;

  return (
    <div className="space-y-4">
      <Link to="/incidents" className="text-sm text-signal hover:underline">
        ← Back to incidents
      </Link>

      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-semibold text-ink">
              {incident.title ?? "Untitled incident"}
            </h1>
            <Badge tone={severityBadgeTone(incident.severity)}>
              {incident.severity ?? "n/a"}
            </Badge>
            <Badge tone="info">{incident.status ?? "unknown"}</Badge>
          </div>
          <p className="mt-2 max-w-3xl text-sm leading-relaxed text-ink-muted">
            {incident.summary ?? "No summary provided."}
          </p>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-[1fr_1.2fr]">
        <Panel title="Context">
          <dl className="grid gap-3 text-sm">
            <div>
              <dt className="text-ink-muted">Service</dt>
              <dd className="font-medium text-ink">{incident.service_id}</dd>
            </div>
            <div>
              <dt className="text-ink-muted">Environment</dt>
              <dd className="font-medium text-ink">{incident.environment}</dd>
            </div>
            <div>
              <dt className="text-ink-muted">Started</dt>
              <dd className="font-mono text-xs text-ink">{incident.started_at ?? "—"}</dd>
            </div>
            <div>
              <dt className="text-ink-muted">Signals</dt>
              <dd className="mt-1 flex flex-wrap gap-1">
                {(incident.signal_summaries ?? []).length === 0 && (
                  <span className="text-ink-muted">None listed</span>
                )}
                {(incident.signal_summaries ?? []).map((signal) => (
                  <Badge key={signal} tone="neutral">
                    {signal}
                  </Badge>
                ))}
              </dd>
            </div>
            <div>
              <dt className="text-ink-muted">Incident ID</dt>
              <dd className="break-all font-mono text-xs text-ink">{incident.incident_id}</dd>
            </div>
          </dl>
        </Panel>

        <DiagnosisPanel
          diagnosis={activeDiagnosis}
          diagnoses={diagnoses}
          isQueuing={queueMutation.isPending}
          queueError={
            queueMutation.isError
              ? queueMutation.error instanceof ApiError
                ? queueMutation.error.message
                : "Failed to queue diagnosis"
              : null
          }
          onRunDiagnosis={() => queueMutation.mutate()}
          onSelectDiagnosis={setSelectedDiagnosisId}
        />
      </div>
    </div>
  );
}
