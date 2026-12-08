/** Typed fetch helper for the AutoResolve API. */

import { getApiBaseUrl } from "@/lib/config";
import { ApiError, type ApiErrorBody } from "@/api/types";
import { clearSession, getAccessToken, getRefreshToken, setSession } from "@/features/auth/session";

function newRequestId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `req-${Date.now()}`;
}

export type RequestOptions = {
  method?: string;
  body?: unknown;
  headers?: Record<string, string>;
  signal?: AbortSignal;
  skipAuth?: boolean;
};

type RefreshPayload = {
  access_token: string;
  refresh_token: string;
  user: {
    id: string;
    email: string;
    role: string;
    full_name?: string | null;
    is_active?: boolean;
  };
};

let refreshInFlight: Promise<boolean> | null = null;

async function tryRefresh(): Promise<boolean> {
  if (refreshInFlight) return refreshInFlight;
  refreshInFlight = (async () => {
    const refreshToken = getRefreshToken();
    if (!refreshToken) return false;
    try {
      const base = getApiBaseUrl();
      const response = await fetch(`${base}/api/v1/auth/refresh`, {
        method: "POST",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
          "X-Request-Id": newRequestId(),
        },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
      if (!response.ok) {
        clearSession();
        return false;
      }
      const body = (await response.json()) as RefreshPayload;
      setSession(body);
      return true;
    } catch {
      clearSession();
      return false;
    } finally {
      refreshInFlight = null;
    }
  })();
  return refreshInFlight;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const base = getApiBaseUrl();
  const url = `${base}${path.startsWith("/") ? path : `/${path}`}`;
  const requestId = newRequestId();
  const headers: Record<string, string> = {
    Accept: "application/json",
    "X-Request-Id": requestId,
    ...options.headers,
  };
  if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  if (!options.skipAuth) {
    const token = getAccessToken();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
  }

  const doFetch = () =>
    fetch(url, {
      method: options.method ?? "GET",
      headers,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      signal: options.signal,
    });

  let response = await doFetch();
  if (response.status === 401 && !options.skipAuth) {
    const ok = await tryRefresh();
    if (ok) {
      const token = getAccessToken();
      if (token) headers.Authorization = `Bearer ${token}`;
      response = await doFetch();
    }
  }

  const text = await response.text();
  let payload: unknown = null;
  if (text) {
    try {
      payload = JSON.parse(text) as unknown;
    } catch {
      payload = { message: text };
    }
  }

  if (!response.ok) {
    const err = (payload ?? {}) as ApiErrorBody;
    throw new ApiError(err.message || response.statusText || "Request failed", {
      code: err.code || "http_error",
      status: response.status,
      requestId: err.request_id || response.headers.get("X-Request-Id") || requestId,
      details: err.details,
    });
  }

  return payload as T;
}
