/** Auth API calls. */

import { apiRequest } from "@/api/client";
import type { StoredUser } from "@/features/auth/session";

export type TokenResponse = {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: StoredUser;
};

export async function login(email: string, password: string): Promise<TokenResponse> {
  return apiRequest<TokenResponse>("/api/v1/auth/login", {
    method: "POST",
    body: { email, password },
    skipAuth: true,
  });
}

export async function refresh(refreshToken: string): Promise<TokenResponse> {
  return apiRequest<TokenResponse>("/api/v1/auth/refresh", {
    method: "POST",
    body: { refresh_token: refreshToken },
    skipAuth: true,
  });
}

export async function fetchMe(): Promise<StoredUser> {
  return apiRequest<StoredUser>("/api/v1/auth/me");
}
