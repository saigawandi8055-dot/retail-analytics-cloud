const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("rac_token");
}

export function setStoredSession(token: string, isGuest: boolean, activeDatasetId?: string) {
  if (typeof window === "undefined") return;
  localStorage.setItem("rac_token", token);
  localStorage.setItem("rac_is_guest", isGuest ? "1" : "0");
  if (activeDatasetId) {
    localStorage.setItem("rac_active_dataset", activeDatasetId);
  }
}

export function clearStoredSession() {
  if (typeof window === "undefined") return;
  generation++;
  pending = undefined;
  localStorage.removeItem("rac_token");
  localStorage.removeItem("rac_is_guest");
  localStorage.removeItem("rac_active_dataset");
}

// All requests during a cold start must share the same guest workspace.
let pending: Promise<string> | undefined;
let generation = 0;

export async function ensureGuestOrUserSession(): Promise<string> {
  const existing = getStoredToken();
  if (existing) return existing;
  if (!pending) {
    const epoch = generation;
    pending = (async () => {
      const res = await fetch(`${API_BASE}/api/auth/guest`, {
        method: "POST", signal: AbortSignal.timeout(150000),
      });
      if (!res.ok) throw new Error("Workspace startup failed. Retry or open the sample dashboard.");
      const data = await res.json();
      if (!data.access_token || generation !== epoch) throw new Error("Session changed. Please retry.");
      const current = getStoredToken();
      if (current) return current;
      setStoredSession(data.access_token, true);
      return data.access_token as string;
    })().finally(() => { if (generation === epoch) pending = undefined; });
  }
  return pending;
}

export async function authorizedRequest(path: string, options: RequestInit = {}) {
  const token = await ensureGuestOrUserSession();
  const headers = new Headers(options.headers);
  const send = (value: string) => {
    headers.set("Authorization", `Bearer ${value}`);
    return fetch(API_BASE + path, { ...options, headers,
      signal: options.signal ?? AbortSignal.timeout(150000) });
  };
  const response = await send(token);
  if (response.status !== 401 || localStorage.getItem("rac_is_guest") === "0") return response;
  if (getStoredToken() === token) clearStoredSession();
  else if (!pending && !getStoredToken()) return response;
  return send(await ensureGuestOrUserSession());
}

export async function apiFetch<T = any>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const res = await authorizedRequest(path, { ...options, headers });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "API request failed");
  }
  return res.json();
}

export async function apiDownload(path: string, filename: string) {
  const res = await authorizedRequest(path);
  if (!res.ok) {
    throw new Error("Download failed");
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export { API_BASE };
