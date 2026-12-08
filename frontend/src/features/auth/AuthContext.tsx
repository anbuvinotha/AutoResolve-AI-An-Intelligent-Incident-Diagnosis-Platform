import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type PropsWithChildren,
} from "react";
import { login as apiLogin, refresh as apiRefresh } from "@/features/auth/api";
import {
  clearSession,
  getAccessToken,
  getRefreshToken,
  getStoredUser,
  setSession,
  type StoredUser,
} from "@/features/auth/session";
import { roleAtLeast } from "@/features/auth/rbac";

type AuthContextValue = {
  user: StoredUser | null;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
  refreshSession: () => Promise<boolean>;
  hasRole: (minimum: string) => boolean;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: PropsWithChildren) {
  const [user, setUser] = useState<StoredUser | null>(() => getStoredUser());

  const login = useCallback(async (email: string, password: string) => {
    const tokens = await apiLogin(email, password);
    setSession(tokens);
    setUser(tokens.user);
  }, []);

  const logout = useCallback(() => {
    clearSession();
    setUser(null);
  }, []);

  const refreshSession = useCallback(async () => {
    const refreshToken = getRefreshToken();
    if (!refreshToken) {
      logout();
      return false;
    }
    try {
      const tokens = await apiRefresh(refreshToken);
      setSession(tokens);
      setUser(tokens.user);
      return true;
    } catch {
      logout();
      return false;
    }
  }, [logout]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isAuthenticated: Boolean(user && getAccessToken()),
      login,
      logout,
      refreshSession,
      hasRole: (minimum: string) => (user ? roleAtLeast(user.role, minimum) : false),
    }),
    [user, login, logout, refreshSession],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return ctx;
}
