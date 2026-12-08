import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "@/api/types";
import { apiRequest } from "@/api/client";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("apiRequest", () => {
  it("returns JSON on success", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        headers: { get: () => "rid-1" },
        text: async () => JSON.stringify({ items: [] }),
      }),
    );
    const data = await apiRequest<{ items: unknown[] }>("/api/v1/incidents");
    expect(data.items).toEqual([]);
  });

  it("throws ApiError on failure envelope", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 404,
        statusText: "Not Found",
        headers: { get: () => "rid-2" },
        text: async () =>
          JSON.stringify({
            code: "not_found",
            message: "incident missing",
            request_id: "rid-2",
          }),
      }),
    );
    await expect(apiRequest("/api/v1/incidents/x")).rejects.toBeInstanceOf(ApiError);
    try {
      await apiRequest("/api/v1/incidents/x");
    } catch (err) {
      expect(err).toBeInstanceOf(ApiError);
      if (err instanceof ApiError) {
        expect(err.code).toBe("not_found");
        expect(err.requestId).toBe("rid-2");
      }
    }
  });
});
