import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { RequireAuth, RequireRole } from "@/features/auth/RequireAuth";

const authState = vi.hoisted(() => ({
  isAuthenticated: false,
  roleOk: false,
}));

vi.mock("@/features/auth/AuthContext", () => ({
  useAuth: () => ({
    isAuthenticated: authState.isAuthenticated,
    hasRole: () => authState.roleOk,
  }),
}));

describe("RequireAuth", () => {
  it("redirects unauthenticated users to login", () => {
    authState.isAuthenticated = false;
    render(
      <MemoryRouter initialEntries={["/incidents"]}>
        <Routes>
          <Route path="/login" element={<div>login-page</div>} />
          <Route
            path="/incidents"
            element={
              <RequireAuth>
                <div>secret</div>
              </RequireAuth>
            }
          />
        </Routes>
      </MemoryRouter>,
    );
    expect(screen.getByText("login-page")).toBeTruthy();
  });

  it("renders children when authenticated", () => {
    authState.isAuthenticated = true;
    render(
      <MemoryRouter>
        <RequireAuth>
          <div>secret</div>
        </RequireAuth>
      </MemoryRouter>,
    );
    expect(screen.getByText("secret")).toBeTruthy();
  });
});

describe("RequireRole", () => {
  it("shows denial when role is insufficient", () => {
    authState.isAuthenticated = true;
    authState.roleOk = false;
    render(
      <MemoryRouter>
        <RequireRole minimum="engineer">
          <div>allowed</div>
        </RequireRole>
      </MemoryRouter>,
    );
    expect(screen.getByText(/engineer/i)).toBeTruthy();
    expect(screen.queryByText("allowed")).toBeNull();
  });
});
