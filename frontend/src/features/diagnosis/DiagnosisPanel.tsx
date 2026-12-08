import type { Diagnosis } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Panel } from "@/components/ui/Panel";
import { FeedbackForm } from "@/features/feedback/FeedbackForm";
import { useAuth } from "@/features/auth";
import { formatConfidence, shortId } from "@/lib/format";

function statusTone(status: string) {
  if (status === "succeeded") return "ok" as const;
  if (status === "failed") return "danger" as const;
  if (status === "running" || status === "queued") return "info" as const;
  return "neutral" as const;
}

type DiagnosisPanelProps = {
  diagnosis: Diagnosis | null | undefined;
  diagnoses: Diagnosis[];
  isQueuing: boolean;
  queueError: string | null;
  onRunDiagnosis: () => void;
  onSelectDiagnosis: (diagnosisId: string) => void;
};

export function DiagnosisPanel({
  diagnosis,
  diagnoses,
  isQueuing,
  queueError,
  onRunDiagnosis,
  onSelectDiagnosis,
}: DiagnosisPanelProps) {
  const { hasRole } = useAuth();
  const canDiagnose = hasRole("engineer");

  return (
    <div className="space-y-4">
      <Panel
        title="AI diagnosis"
        actions={
          <Button onClick={onRunDiagnosis} disabled={isQueuing || !canDiagnose} title={!canDiagnose ? "Requires engineer role" : undefined}>
            {isQueuing ? "Queueing…" : "Run diagnosis"}
          </Button>
        }
      >
        {!canDiagnose && (
          <p className="mb-3 text-sm text-ink-muted">
            Viewer role can inspect diagnoses but cannot queue new runs.
          </p>
        )}
        {queueError && <p className="mb-3 text-sm text-signal-danger">{queueError}</p>}

        {!diagnosis && (
          <p className="text-sm text-ink-muted">
            No diagnosis selected. Run diagnosis or pick a prior run from the history list.
          </p>
        )}

        {diagnosis && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={statusTone(diagnosis.status)}>{diagnosis.status}</Badge>
              <span className="font-mono text-xs text-ink-muted">
                {shortId(diagnosis.diagnosis_id, 12)}
              </span>
              {diagnosis.confidence != null && (
                <span className="text-sm text-ink-muted">
                  Confidence {formatConfidence(diagnosis.confidence)}
                </span>
              )}
            </div>

            {(diagnosis.status === "queued" || diagnosis.status === "running") && (
              <p className="text-sm text-signal">Working — polling until the result is ready…</p>
            )}

            {diagnosis.status === "failed" && (
              <div className="rounded-md border border-signal-danger/30 bg-signal-danger/10 p-3 text-sm">
                <p className="font-medium text-signal-danger">
                  {diagnosis.error_code ?? "diagnosis_failed"}
                </p>
                <p className="mt-1 text-ink-muted">{diagnosis.error_message ?? "Unknown failure"}</p>
              </div>
            )}

            {diagnosis.status === "succeeded" && (
              <>
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
                    Root cause hypothesis
                  </h3>
                  <p className="mt-1 text-sm leading-relaxed text-ink">
                    {diagnosis.root_cause_hypothesis}
                  </p>
                </div>

                {diagnosis.recommended_actions && diagnosis.recommended_actions.length > 0 && (
                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
                      Recommended actions
                    </h3>
                    <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-ink">
                      {diagnosis.recommended_actions.map((action) => (
                        <li key={action}>{action}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {diagnosis.evidence && diagnosis.evidence.length > 0 && (
                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
                      Evidence
                    </h3>
                    <ul className="mt-2 space-y-2">
                      {diagnosis.evidence.map((item, idx) => (
                        <li
                          key={`${item.doc_id ?? "ev"}-${idx}`}
                          className="rounded border border-white/10 bg-canvas/50 p-2 text-sm"
                        >
                          <p className="font-mono text-xs text-signal">
                            {item.doc_id ?? "unknown doc"}
                            {item.snippet_hash ? ` · ${item.snippet_hash}` : ""}
                          </p>
                          {item.note && <p className="mt-1 text-ink-muted">{String(item.note)}</p>}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                <dl className="grid gap-1 font-mono text-xs text-ink-muted sm:grid-cols-2">
                  <div>prompt: {diagnosis.prompt_version ?? "—"}</div>
                  <div>model: {diagnosis.model_version ?? "—"}</div>
                  <div>retriever: {diagnosis.retriever_version ?? "—"}</div>
                  <div>mlflow: {diagnosis.mlflow_run_id ?? "—"}</div>
                </dl>
              </>
            )}
          </div>
        )}
      </Panel>

      <Panel title="Diagnosis history">
        {diagnoses.length === 0 ? (
          <p className="text-sm text-ink-muted">No prior diagnoses for this incident.</p>
        ) : (
          <ul className="divide-y divide-white/5">
            {diagnoses.map((item) => (
              <li key={item.diagnosis_id} className="flex items-center justify-between gap-3 py-2">
                <button
                  type="button"
                  className="text-left text-sm text-ink hover:text-signal"
                  onClick={() => onSelectDiagnosis(item.diagnosis_id)}
                >
                  <span className="font-mono text-xs">{shortId(item.diagnosis_id, 12)}</span>
                  <span className="ml-2 text-ink-muted">{item.created_at ?? ""}</span>
                </button>
                <Badge tone={statusTone(item.status)}>{item.status}</Badge>
              </li>
            ))}
          </ul>
        )}
      </Panel>

      {diagnosis?.status === "succeeded" && (
        <FeedbackForm diagnosisId={diagnosis.diagnosis_id} incidentId={diagnosis.incident_id} />
      )}
    </div>
  );
}
