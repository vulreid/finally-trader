import type { AssistantResponse, AuthResponse, Settings, Trade, Workstation } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8200";

async function request<T>(path: string, token: string | null, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!response.ok) {
    let detail = `Request failed with ${response.status}`;
    try {
      const payload = await response.json();
      detail = payload.detail ?? detail;
    } catch {
      // Keep generic detail for non-JSON responses.
    }
    throw new Error(Array.isArray(detail) ? detail.map((item) => item.msg).join(", ") : detail);
  }
  return (await response.json()) as T;
}

export function login(email: string, password: string) {
  return request<AuthResponse>("/api/auth/login", null, {
    method: "POST",
    body: JSON.stringify({ email, password })
  });
}

export function signup(name: string, email: string, password: string) {
  return request<AuthResponse>("/api/auth/signup", null, {
    method: "POST",
    body: JSON.stringify({ name, email, password })
  });
}

export function fetchWorkstation(token: string) {
  return request<Workstation>("/api/workstation", token);
}

export function updateSettings(token: string, payload: Partial<Settings>) {
  return request<Settings>("/api/settings", token, {
    method: "PATCH",
    body: JSON.stringify(payload)
  });
}

export function createTrade(token: string, symbol: string, side: string, quantity: number) {
  return request<Trade>("/api/trades", token, {
    method: "POST",
    body: JSON.stringify({ symbol, side, quantity })
  });
}

export function createWatchlistSymbol(token: string, symbol: string, name?: string) {
  return request<{ symbol: string; name: string }>("/api/watchlist", token, {
    method: "POST",
    body: JSON.stringify({ symbol, name })
  });
}

export function sendAssistant(token: string, message: string) {
  return request<AssistantResponse>("/api/assistant", token, {
    method: "POST",
    body: JSON.stringify({ message })
  });
}

export function confirmAction(token: string, actionId: number) {
  return request(`/api/assistant/actions/${actionId}/confirm`, token, { method: "POST" });
}

export function rejectAction(token: string, actionId: number) {
  return request(`/api/assistant/actions/${actionId}`, token, { method: "DELETE" });
}

export function workstationStreamUrl(token: string) {
  return `${API_BASE}/api/workstation/stream?token=${encodeURIComponent(token)}`;
}
