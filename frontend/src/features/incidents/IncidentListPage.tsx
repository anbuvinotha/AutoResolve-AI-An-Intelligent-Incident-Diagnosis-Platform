import { Link } from "react-router-dom";
import { ApiError } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Panel } from "@/components/ui/Panel";
import { useIncidents } from "@/features/incidents/hooks";
import { severityTone, shortId } from "@/lib/format";

function severityBadgeTone(severity: string | null | undefined) {
  const tone = severityTone(severity);
  if (tone === "danger") return "danger" as const;
  if (tone === "warn") return "warn" as const;
  if (tone === "ok") return "ok" as const;
  return "neutral" as const;
}

export function IncidentListPage() {
  const { data, isLoading, isError, error, refetch, isFetching } = useIncidents();

  return (
    <div className="space-y-4">
      <div className="flex items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-ink">Incidents</h1>
          <p className="mt-1 text-sm text-ink-muted">
            Browse Gold incident summaries and run AI diagnosis.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void refetch()}
          className="text-sm text-signal hover:underline disabled:opacity-50"
          disabled={isFetching}
        >
          {isFetching ? "Refreshing…" : "Refresh"}
        </button>
      </div>

      <Panel>
        {isLoading && <p className="text-sm text-ink-muted">Loading incidents…</p>}
        {isError && (
          <div className="space-y-2 text-sm">
            <p className="text-signal-danger">
              {error instanceof ApiError ? error.message : "Failed to load incidents"}
            </p>
            {error instanceof ApiError && error.requestId && (
              <p className="font-mono text-xs text-ink-muted">request_id: {error.requestId}</p>
            )}
          </div>
        )}
        {data && data.items.length === 0 && (
          <p className="text-sm text-ink-muted">No incidents found.</p>
        )}
        {data && data.items.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-white/10 text-xs uppercase tracking-wide text-ink-muted">
                  <th className="px-2 py-2 font-medium">Severity</th>
                  <th className="px-2 py-2 font-medium">Title</th>
                  <th className="px-2 py-2 font-medium">Service</th>
                  <th className="px-2 py-2 font-medium">Env</th>
                  <th className="px-2 py-2 font-medium">Status</th>
                  <th className="px-2 py-2 font-medium">Started</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((incident) => (
                  <tr
                    key={incident.incident_id}
                    className="border-b border-white/5 hover:bg-white/[0.03]"
                  >
                    <td className="px-2 py-3">
                      <Badge tone={severityBadgeTone(incident.severity)}>
                        {incident.severity ?? "n/a"}
                      </Badge>
                    </td>
                    <td className="px-2 py-3">
                      <Link
                        to={`/incidents/${incident.incident_id}`}
                        className="font-medium text-ink hover:text-signal"
                      >
                        {incident.title ?? shortId(incident.incident_id)}
                      </Link>
                      <p className="mt-0.5 font-mono text-xs text-ink-muted">
                        {shortId(incident.incident_id, 12)}
                      </p>
                    </td>
                    <td className="px-2 py-3 text-ink-muted">{incident.service_id}</td>
                    <td className="px-2 py-3 text-ink-muted">{incident.environment}</td>
                    <td className="px-2 py-3">
                      <Badge tone="info">{incident.status ?? "unknown"}</Badge>
                    </td>
                    <td className="px-2 py-3 font-mono text-xs text-ink-muted">
                      {incident.started_at ?? "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
    </div>
  );
}
