/** Feedback API client. */

import { apiRequest } from "@/api/client";

export type FeedbackRating = "agree" | "disagree" | "partial";

export type Feedback = {
  feedback_id: string;
  incident_id: string;
  diagnosis_id: string;
  user_id: string;
  rating: string;
  corrected_root_cause?: string | null;
  notes?: string | null;
  service_id?: string | null;
  environment?: string | null;
  synced_at?: string | null;
  created_at?: string | null;
};

export type SubmitFeedbackInput = {
  incident_id: string;
  diagnosis_id: string;
  rating: FeedbackRating;
  corrected_root_cause?: string | null;
  notes?: string | null;
};

export async function submitFeedback(input: SubmitFeedbackInput): Promise<Feedback> {
  return apiRequest<Feedback>("/api/v1/feedback", {
    method: "POST",
    body: input,
  });
}

export async function listFeedback(opts?: {
  incidentId?: string;
  diagnosisId?: string;
  limit?: number;
}): Promise<{ items: Feedback[] }> {
  const params = new URLSearchParams();
  if (opts?.incidentId) params.set("incident_id", opts.incidentId);
  if (opts?.diagnosisId) params.set("diagnosis_id", opts.diagnosisId);
  if (opts?.limit) params.set("limit", String(opts.limit));
  const qs = params.toString();
  return apiRequest<{ items: Feedback[] }>(`/api/v1/feedback${qs ? `?${qs}` : ""}`);
}
