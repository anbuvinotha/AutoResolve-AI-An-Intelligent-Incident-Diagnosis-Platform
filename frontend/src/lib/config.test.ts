import { describe, expect, it } from "vitest";
import { getApiBaseUrl } from "./config";

describe("getApiBaseUrl", () => {
  it("returns a non-empty default when env is unset", () => {
    const url = getApiBaseUrl();
    expect(url.length).toBeGreaterThan(0);
    expect(url.startsWith("http")).toBe(true);
  });
});
