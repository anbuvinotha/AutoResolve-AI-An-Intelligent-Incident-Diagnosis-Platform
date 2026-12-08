import { useState, type FormEvent } from "react";
import { ApiError } from "@/api/types";
import { Button } from "@/components/ui/Button";
import { Panel } from "@/components/ui/Panel";
import { useAuth } from "@/features/auth";
import { submitFeedback, type FeedbackRating } from "@/features/feedback/api";

type FeedbackFormProps = {
  incidentId: string;
  diagnosisId: string;
};

export function FeedbackForm({ incidentId, diagnosisId }: FeedbackFormProps) {
  const { hasRole } = useAuth();
  const canSubmit = hasRole("engineer");
  const [rating, setRating] = useState<FeedbackRating | "">("");
  const [correctedRootCause, setCorrectedRootCause] = useState("");
  const [notes, setNotes] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!canSubmit) {
      setError("Engineer role required to submit feedback.");
      return;
    }
    if (!rating) {
      setError("Choose agree, disagree, or partial before submitting.");
      return;
    }
    setPending(true);
    setError(null);
    setMessage(null);
    try {
      const result = await submitFeedback({
        incident_id: incidentId,
        diagnosis_id: diagnosisId,
        rating,
        corrected_root_cause: correctedRootCause.trim() || null,
        notes: notes.trim() || null,
      });
      setMessage(`Feedback saved (${result.feedback_id.slice(0, 8)}…). Sync to Gold is admin/job-mediated.`);
      setRating("");
      setCorrectedRootCause("");
      setNotes("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to submit feedback");
    } finally {
      setPending(false);
    }
  }

  return (
    <Panel title="Engineer feedback">
      <form className="space-y-3" onSubmit={onSubmit}>
        <p className="text-sm text-ink-muted">
          Rate this diagnosis. Corrections with agree/partial feed unapproved knowledge candidates after Gold sync.
        </p>
        {!canSubmit && (
          <p className="text-sm text-ink-muted">Viewer accounts can inspect diagnoses but cannot submit feedback.</p>
        )}
        <div className="flex flex-wrap gap-2">
          {(
            [
              ["agree", "Agree", "primary"],
              ["partial", "Partial", "secondary"],
              ["disagree", "Disagree", "danger"],
            ] as const
          ).map(([value, label, variant]) => (
            <Button
              key={value}
              type="button"
              variant={rating === value ? variant : "secondary"}
              disabled={!canSubmit}
              onClick={() => setRating(value)}
            >
              {label}
            </Button>
          ))}
        </div>
        <label className="block text-sm text-ink-muted">
          Corrected root cause
          <textarea
            className="mt-1 w-full rounded-md border border-white/10 bg-canvas px-3 py-2 text-sm text-ink outline-none focus:border-signal disabled:opacity-50"
            rows={2}
            value={correctedRootCause}
            disabled={!canSubmit}
            onChange={(e) => setCorrectedRootCause(e.target.value)}
            placeholder="Required for knowledge candidate when agree/partial"
          />
        </label>
        <label className="block text-sm text-ink-muted">
          Notes
          <textarea
            className="mt-1 w-full rounded-md border border-white/10 bg-canvas px-3 py-2 text-sm text-ink outline-none focus:border-signal disabled:opacity-50"
            rows={2}
            value={notes}
            disabled={!canSubmit}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Optional context for the knowledge loop"
          />
        </label>
        <Button type="submit" variant="secondary" disabled={pending || !canSubmit}>
          {pending ? "Submitting…" : "Submit feedback"}
        </Button>
        {error && <p className="text-sm text-signal-danger">{error}</p>}
        {message && <p className="text-sm text-signal-ok">{message}</p>}
      </form>
    </Panel>
  );
}
