import { describe, expect, it } from "vitest";
import { formatConfidence, isTerminalDiagnosisStatus, severityTone, shortId } from "./format";

describe("format helpers", () => {
  it("formats confidence percentages", () => {
    expect(formatConfidence(0.82)).toBe("82%");
    expect(formatConfidence(null)).toBe("—");
  });

  it("detects terminal diagnosis statuses", () => {
    expect(isTerminalDiagnosisStatus("succeeded")).toBe(true);
    expect(isTerminalDiagnosisStatus("failed")).toBe(true);
    expect(isTerminalDiagnosisStatus("running")).toBe(false);
  });

  it("maps severity tones", () => {
    expect(severityTone("critical")).toBe("danger");
    expect(severityTone("low")).toBe("ok");
    expect(severityTone(undefined)).toBe("muted");
  });

  it("shortens ids", () => {
    expect(shortId("abcdefghijklmnop", 8)).toBe("abcdefgh…");
    expect(shortId("short")).toBe("short");
  });
});
