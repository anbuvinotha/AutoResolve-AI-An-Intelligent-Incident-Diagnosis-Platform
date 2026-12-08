import { describe, expect, it, vi, beforeEach, afterEach } from "vitest";
import { cleanup, render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { LoginPage } from "@/features/auth/LoginPage";
import { ApiError } from "@/api/types";

const login = vi.fn();
const navigate = vi.fn();

vi.mock("@/features/auth/AuthContext", () => ({
  useAuth: () => ({
    login,
    isAuthenticated: false,
    hasRole: () => false,
  }),
}));

vi.mock("react-router-dom", async () => {
  const actual = await vi.importActual<typeof import("react-router-dom")>("react-router-dom");
  return {
    ...actual,
    useNavigate: () => navigate,
    useLocation: () => ({ pathname: "/login", state: null }),
  };
});

function submitButton(container: HTMLElement): HTMLButtonElement {
  const button = container.querySelector<HTMLButtonElement>('button[type="submit"]');
  if (!button) throw new Error("submit button missing");
  return button;
}

describe("LoginPage", () => {
  beforeEach(() => {
    login.mockReset();
    navigate.mockReset();
  });

  afterEach(() => {
    cleanup();
  });

  it("renders brand and sign-in form", () => {
    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>,
    );
    expect(screen.getByText("AutoResolve AI")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Sign in" })).toBeTruthy();
    expect(submitButton(document.body)).toBeTruthy();
  });

  it("submits credentials and navigates on success", async () => {
    login.mockResolvedValueOnce(undefined);
    const { container } = render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>,
    );
    fireEvent.click(submitButton(container));
    await waitFor(() => expect(login).toHaveBeenCalled());
    expect(login.mock.calls[0]?.[0]).toContain("@autoresolve.example.com");
    await waitFor(() => expect(navigate).toHaveBeenCalled());
  });

  it("shows API errors", async () => {
    login.mockRejectedValueOnce(
      new ApiError("Invalid credentials", { code: "unauthorized", status: 401 }),
    );
    const { container } = render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>,
    );
    fireEvent.click(submitButton(container));
    await waitFor(() => expect(screen.getByText("Invalid credentials")).toBeTruthy());
  });
});
