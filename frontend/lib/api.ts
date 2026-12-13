export class ApiError extends Error {
  readonly code: string;
  readonly fields: Record<string, string>;

  constructor(code: string, message: string, fields: Record<string, string>) {
    super(message);
    this.code = code;
    this.fields = fields;
  }
}

let csrfToken: string | null = null;

async function csrf(): Promise<string> {
  if (csrfToken) {
    return csrfToken;
  }
  const response = await fetch("/api/v1/auth/csrf", { credentials: "include" });
  const body: unknown = await response.json();
  if (!response.ok || !isRecord(body) || typeof body.csrf_token !== "string") {
    throw new ApiError("csrf_failed", "Refresh the page and try again", {});
  }
  csrfToken = body.csrf_token;
  return csrfToken;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const method = (init.method ?? "GET").toUpperCase();
  const headers = new Headers(init.headers);
  if (method !== "GET" && method !== "HEAD") {
    headers.set("X-CSRF-Token", await csrf());
  }
  if (init.body !== undefined && !headers.has("content-type")) {
    headers.set("content-type", "application/json");
  }
  const response = await fetch(`/api/v1${path}`, {
    ...init,
    method,
    headers,
    credentials: "include",
  });
  if (response.status === 204) {
    return undefined as T;
  }
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const error = isRecord(body) ? body.error : null;
    if (isRecord(error) && typeof error.message === "string") {
      const fields = isRecord(error.fields) ? stringFields(error.fields) : {};
      throw new ApiError(typeof error.code === "string" ? error.code : "http_error", error.message, fields);
    }
    throw new ApiError("http_error", "Something went wrong", {});
  }
  return body as T;
}

function stringFields(fields: Record<string, unknown>): Record<string, string> {
  const out: Record<string, string> = {};
  for (const [key, value] of Object.entries(fields)) {
    if (typeof value === "string") {
      out[key] = value;
    }
  }
  return out;
}

export function clearCsrf(): void {
  csrfToken = null;
}

export type Profile = {
  id: string;
  email: string;
  name: string;
  phone_e164: string | null;
  roles: string[];
};
