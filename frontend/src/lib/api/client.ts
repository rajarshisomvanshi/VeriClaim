/** Low-level HTTP client: base URL resolution and error normalisation. */

// Browser-facing API base. Defaults to a same-origin path that the Vite dev server
// (development) or nginx (Docker) forwards to the backend.
const API_BASE = (import.meta.env.VITE_API_BASE_URL || "/api/v1").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, init);
  } catch {
    throw new ApiError("Cannot reach the VeriClaim API. Is the backend running?", 0);
  }
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = Array.isArray(body?.detail) ? body.detail.map((d: { msg?: string }) => d.msg).filter(Boolean).join("; ") : "";
    throw new ApiError(body?.error ? `${body.error}${detail ? ` ${detail}` : ""}` : `Request failed (${response.status})`, response.status);
  }
  return body as T;
}
