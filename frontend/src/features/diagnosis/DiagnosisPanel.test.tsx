import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { DiagnosisPanel } from "@/features/diagnosis/DiagnosisPanel";
import type { Diagnosis } from "@/api/types";

vi.mock("@/features/auth", () => ({
  useAuth: () => ({
    hasRole: (role: string) => role === "engineer" || role === "viewer",
  }),
}));

vi.mock("@/features/feedback/FeedbackForm", () => ({
  FeedbackForm: () => <div>feedback-form</div>,
}));

const succeeded: Diagnosis = {
  diagnosis_id: "diag-1",
  incident_id: "inc-1",
  status: "succeeded",
  root_cause_hypothesis: "Connection pool exhaustion",
  confidence: 0.82,
  evidence: [{ doc_id: "d1" }],
  recommended_actions: ["Scale pool"],
  model_version: "offline-heuristic-v1",
  prompt_version: "diagnosis-prompt-v1",
  retriever_version: "rag-v1",
};

describe("DiagnosisPanel", () => {
  it("shows hypothesis and run control for engineers", () => {
    render(
      <DiagnosisPanel
        diagnosis={succeeded}
        diagnoses={[succeeded]}
        isQueuing={false}
        queueError={null}
        onRunDiagnosis={vi.fn()}
        onSelectDiagnosis={vi.fn()}
      />,
    );
    expect(screen.getByText("AI diagnosis")).toBeTruthy();
    expect(screen.getByText("Connection pool exhaustion")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Run diagnosis" })).toBeTruthy();
    expect(screen.getByText("feedback-form")).toBeTruthy();
  });
});
