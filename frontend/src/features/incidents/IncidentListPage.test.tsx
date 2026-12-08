import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { IncidentListPage } from "@/features/incidents/IncidentListPage";

vi.mock("@/features/incidents/hooks", () => ({
  useIncidents: () => ({
    data: {
      items: [
        {
          incident_id: "inc-abc-123",
          title: "Checkout latency",
          service_id: "checkout",
          environment: "prod",
          severity: "high",
          status: "open",
          started_at: "2026-08-10T00:00:00Z",
        },
      ],
    },
    isLoading: false,
    isError: false,
    error: null,
    refetch: vi.fn(),
    isFetching: false,
  }),
}));

describe("IncidentListPage", () => {
  it("renders incident rows", () => {
    const client = new QueryClient();
    render(
      <QueryClientProvider client={client}>
        <MemoryRouter>
          <IncidentListPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );
    expect(screen.getByRole("heading", { name: "Incidents" })).toBeTruthy();
    expect(screen.getByText("Checkout latency")).toBeTruthy();
    expect(screen.getByText("checkout")).toBeTruthy();
    expect(screen.getByText("prod")).toBeTruthy();
  });
});
