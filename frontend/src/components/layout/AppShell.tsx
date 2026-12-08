import { NavLink, Outlet } from "react-router-dom";
import { Button } from "@/components/ui/Button";
import { useAuth } from "@/features/auth";
import { getApiBaseUrl } from "@/lib/config";
import { cn } from "@/lib/utils";

const navClass = ({ isActive }: { isActive: boolean }) =>
  cn(
    "rounded-md px-3 py-2 text-sm font-medium transition",
    isActive ? "bg-signal/15 text-signal" : "text-ink-muted hover:bg-white/5 hover:text-ink",
  );

export function AppShell() {
  const apiBase = getApiBaseUrl();
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen">
      <header className="border-b border-white/10 bg-canvas/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
          <div className="flex items-center gap-6">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.18em] text-signal">
                AutoResolve AI
              </p>
              <p className="text-sm text-ink-muted">Operations console</p>
            </div>
            <nav className="flex items-center gap-1">
              <NavLink to="/incidents" className={navClass} end>
                Incidents
              </NavLink>
            </nav>
          </div>
          <div className="flex items-center gap-3">
            <div className="hidden text-right sm:block">
              <p className="text-sm text-ink">{user?.full_name || user?.email}</p>
              <p className="font-mono text-xs uppercase text-ink-muted">{user?.role}</p>
            </div>
            <Button variant="ghost" onClick={logout}>
              Sign out
            </Button>
            <p className="hidden font-mono text-xs text-ink-muted lg:block" title="API base URL">
              {apiBase}
            </p>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">
        <Outlet />
      </main>
    </div>
  );
}
