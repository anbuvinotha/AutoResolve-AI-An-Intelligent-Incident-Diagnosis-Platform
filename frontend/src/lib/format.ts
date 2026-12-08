/** Shared display helpers for the ops console. */

export function formatConfidence(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "—";
  }
  return `${Math.round(value * 100)}%`;
}

export function isTerminalDiagnosisStatus(status: string): boolean {
  return status === "succeeded" || status === "failed";
}

export function severityTone(severity: string | null | undefined): "danger" | "warn" | "ok" | "muted" {
  const s = (severity ?? "").toLowerCase();
  if (s === "critical" || s === "high") return "danger";
  if (s === "medium" || s === "warning") return "warn";
  if (s === "low" || s === "info") return "ok";
  return "muted";
}

export function shortId(id: string, keep = 8): string {
  if (id.length <= keep + 3) return id;
  return `${id.slice(0, keep)}…`;
}
