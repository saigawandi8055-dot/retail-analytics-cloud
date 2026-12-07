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
  localStorage.removeItem("rac_token");
  localStorage.removeItem("rac_is_guest");
  localStorage.removeItem("rac_active_dataset");
}

export async function ensureGuestOrUserSession(): Promise<string> {
  const existing = getStoredToken();
  if (existing) return existing;
  const res = await fetch(`${API_BASE}/api/auth/guest`, { method: "POST" });
  if (!res.ok) throw new Error("Failed to initialize guest workspace");
  const data = await res.json();
  setStoredSession(data.access_token, true);
  return data.access_token;
}

export async function apiFetch<T = any>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = await ensureGuestOrUserSession();
  const headers = new Headers(options.headers || {});
  headers.set("Authorization", `Bearer ${token}`);
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let res = await fetch(`${API_BASE}${path}`, { ...options, headers });

  // If guest/expired token, re-init guest once
  if (res.status === 401 && localStorage.getItem("rac_is_guest") === "1") {
    clearStoredSession();
    const freshToken = await ensureGuestOrUserSession();
    headers.set("Authorization", `Bearer ${freshToken}`);
    res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  }

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "API request failed");
  }
  return res.json();
}

export async function apiDownload(path: string, filename: string) {
  const token = await ensureGuestOrUserSession();
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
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
