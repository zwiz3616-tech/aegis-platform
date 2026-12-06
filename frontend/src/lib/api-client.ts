const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem("aegis_access_token");
}

export function setTokens(accessToken: string, refreshToken: string) {
  window.localStorage.setItem("aegis_access_token", accessToken);
  window.localStorage.setItem("aegis_refresh_token", refreshToken);
}

export function clearTokens() {
  window.localStorage.removeItem("aegis_access_token");
  window.localStorage.removeItem("aegis_refresh_token");
}

export function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem("aegis_refresh_token");
}

async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = getRefreshToken();
  if (!refreshToken) return null;
  const resp = await fetch(`${API_BASE_URL}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
  if (!resp.ok) return null;
  const body = await resp.json();
  window.localStorage.setItem("aegis_access_token", body.access_token);
  return body.access_token as string;
}

interface RequestOptions {
  method?: string;
  body?: unknown;
  isFormData?: boolean;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const doFetch = async (token: string | null): Promise<Response> => {
    const headers: Record<string, string> = {};
    if (token) headers["Authorization"] = `Bearer ${token}`;
    let body: BodyInit | undefined;
    if (options.body !== undefined) {
      if (options.isFormData) {
        body = options.body as FormData;
      } else {
        headers["Content-Type"] = "application/json";
        body = JSON.stringify(options.body);
      }
    }
    return fetch(`${API_BASE_URL}${path}`, { method: options.method ?? "GET", headers, body });
  };

  let token = getAccessToken();
  let resp = await doFetch(token);

  if (resp.status === 401 && getRefreshToken()) {
    token = await refreshAccessToken();
    resp = await doFetch(token);
  }

  if (!resp.ok) {
    let code = "http_error";
    let message = resp.statusText;
    try {
      const errBody = await resp.json();
      code = errBody.error?.code ?? code;
      message = errBody.error?.message ?? message;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(resp.status, code, message);
  }

  if (resp.status === 204) return undefined as T;
  return resp.json() as Promise<T>;
}

export async function apiStream(
  path: string,
  body: unknown,
  onChunk: (text: string) => void
): Promise<void> {
  const token = getAccessToken();
  const resp = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(body),
  });
  if (!resp.ok || !resp.body) {
    throw new ApiError(resp.status, "stream_error", "Failed to stream response");
  }
  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split("\n\n");
    buffer = events.pop() ?? "";
    for (const evt of events) {
      const line = evt.split("\n").find((l) => l.startsWith("data:"));
      if (line) onChunk(line.slice(5).trim());
    }
  }
}

export { API_BASE_URL };
