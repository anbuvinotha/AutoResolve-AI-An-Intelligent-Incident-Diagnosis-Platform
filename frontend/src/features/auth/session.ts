/** Auth token storage (sessionStorage). Prefer httpOnly cookies in later hardening. */

const ACCESS_KEY = "autoresolve.access_token";
const REFRESH_KEY = "autoresolve.refresh_token";
const USER_KEY = "autoresolve.user";

export type StoredUser = {
  id: string;
  email: string;
  role: string;
  full_name?: string | null;
  is_active?: boolean;
};

export function getAccessToken(): string | null {
  return sessionStorage.getItem(ACCESS_KEY);
}

export function getRefreshToken(): string | null {
  return sessionStorage.getItem(REFRESH_KEY);
}

export function getStoredUser(): StoredUser | null {
  const raw = sessionStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as StoredUser;
  } catch {
    return null;
  }
}

export function setSession(tokens: {
  access_token: string;
  refresh_token: string;
  user: StoredUser;
}): void {
  sessionStorage.setItem(ACCESS_KEY, tokens.access_token);
  sessionStorage.setItem(REFRESH_KEY, tokens.refresh_token);
  sessionStorage.setItem(USER_KEY, JSON.stringify(tokens.user));
}

export function clearSession(): void {
  sessionStorage.removeItem(ACCESS_KEY);
  sessionStorage.removeItem(REFRESH_KEY);
  sessionStorage.removeItem(USER_KEY);
}
