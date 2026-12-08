import { useState, type FormEvent } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { ApiError } from "@/api/types";
import { Button } from "@/components/ui/Button";
import { Panel } from "@/components/ui/Panel";
import { useAuth } from "@/features/auth/AuthContext";

export function LoginPage() {
  const { login, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("engineer@autoresolve.example.com");
  const [password, setPassword] = useState("ChangeMeEng!");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  if (isAuthenticated) {
    return <Navigate to="/incidents" replace />;
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setPending(true);
    setError(null);
    try {
      await login(email.trim(), password);
      const from = (location.state as { from?: string } | null)?.from ?? "/incidents";
      navigate(from, { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Login failed");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-md flex-col justify-center px-4 py-10">
      <p className="mb-2 text-xs font-semibold uppercase tracking-[0.18em] text-signal">
        AutoResolve AI
      </p>
      <h1 className="mb-6 text-2xl font-semibold text-ink">Sign in</h1>
      <Panel>
        <form className="space-y-4" onSubmit={onSubmit}>
          <label className="block text-sm text-ink-muted">
            Email
            <input
              className="mt-1 w-full rounded-md border border-white/10 bg-canvas px-3 py-2 text-sm text-ink outline-none focus:border-signal"
              type="email"
              autoComplete="username"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </label>
          <label className="block text-sm text-ink-muted">
            Password
            <input
              className="mt-1 w-full rounded-md border border-white/10 bg-canvas px-3 py-2 text-sm text-ink outline-none focus:border-signal"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </label>
          {error && <p className="text-sm text-signal-danger">{error}</p>}
          <Button type="submit" disabled={pending} className="w-full">
            {pending ? "Signing in…" : "Sign in"}
          </Button>
          <p className="text-xs text-ink-muted">
            Local seed users: admin / engineer / viewer @autoresolve.example.com (see auth docs).
          </p>
        </form>
      </Panel>
    </div>
  );
}
