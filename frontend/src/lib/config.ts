/** Runtime frontend configuration from Vite env. */

export function getApiBaseUrl(): string {
  const value = import.meta.env.VITE_API_BASE_URL;
  // Explicit empty string = same-origin (Compose nginx proxies /api + /health).
  if (value === "") {
    return "";
  }
  if (typeof value === "string" && value.trim().length > 0) {
    return value.replace(/\/$/, "");
  }
  return "http://localhost:8000";
}
