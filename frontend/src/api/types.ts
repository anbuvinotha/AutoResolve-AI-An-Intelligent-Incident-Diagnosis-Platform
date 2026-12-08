/** API DTO types aligned with Phase 13 FastAPI schemas. */

export type ApiErrorBody = {
  code: string;
  message: string;
  details?: Record<string, unknown>;
  request_id?: string | null;
};

export type Incident = {
  incident_id: string;
  service_id: string;
  environment: string;
  severity?: string | null;
  status?: string | null;
  title?: string | null;
  summary?: string | null;
  started_at?: string | null;
  signal_summaries?: string[];
};

export type IncidentListResponse = {
  items: Incident[];
  limit: number;
  offset: number;
};

export type DiagnosisAccepted = {
  diagnosis_id: string;
  incident_id: string;
  status: string;
};

export type DiagnosisEvidence = {
  doc_id?: string | null;
  snippet_hash?: string | null;
  table?: string | null;
  note?: string | null;
  source_type?: string | null;
  rank?: number | null;
  score?: number | null;
  [key: string]: unknown;
};

export type Diagnosis = {
  diagnosis_id: string;
  incident_id: string;
  status: "queued" | "running" | "succeeded" | "failed" | string;
  root_cause_hypothesis?: string | null;
  confidence?: number | null;
  evidence?: DiagnosisEvidence[];
  similar_incidents?: Array<Record<string, unknown>>;
  recommended_actions?: string[];
  model_version?: string | null;
  prompt_version?: string | null;
  retriever_version?: string | null;
  mlflow_run_id?: string | null;
  error_code?: string | null;
  error_message?: string | null;
  created_at?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  generated_at?: string | null;
};

export type DiagnosisListResponse = {
  items: Diagnosis[];
};

export class ApiError extends Error {
  readonly code: string;
  readonly status: number;
  readonly requestId?: string;
  readonly details: Record<string, unknown>;

  constructor(
    message: string,
    opts: {
      code: string;
      status: number;
      requestId?: string;
      details?: Record<string, unknown>;
    },
  ) {
    super(message);
    this.name = "ApiError";
    this.code = opts.code;
    this.status = opts.status;
    this.requestId = opts.requestId;
    this.details = opts.details ?? {};
  }
}
