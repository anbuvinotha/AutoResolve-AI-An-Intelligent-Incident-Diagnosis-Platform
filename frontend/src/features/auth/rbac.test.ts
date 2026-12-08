import { describe, expect, it } from "vitest";
import { roleAtLeast } from "./rbac";

describe("roleAtLeast", () => {
  it("compares role ranks", () => {
    expect(roleAtLeast("admin", "engineer")).toBe(true);
    expect(roleAtLeast("viewer", "engineer")).toBe(false);
    expect(roleAtLeast("engineer", "viewer")).toBe(true);
  });
});
