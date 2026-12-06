import type { ModelInfo, PredictionResponse, PropertyPayload } from "../types";

const BASE_URL = (import.meta.env.VITE_API_URL ?? "/api").replace(/\/$/, "");

export type ApiErrorKind = "network" | "validation" | "unavailable" | "server";

export class ApiError extends Error {
  readonly kind: ApiErrorKind;
  readonly status: number | null;
  /** Server-side validation messages keyed by API field name (e.g. "overall_qual"). */
  readonly fieldErrors: Record<string, string>;

  constructor(
    kind: ApiErrorKind,
    message: string,
    status: number | null = null,
    fieldErrors: Record<string, string> = {},
  ) {
    super(message);
    this.name = "ApiError";
    this.kind = kind;
    this.status = status;
    this.fieldErrors = fieldErrors;
  }
}

interface FastApiValidationItem {
  loc: (string | number)[];
  msg: string;
}

function parseValidation(detail: unknown): Record<string, string> {
  const result: Record<string, string> = {};
  if (!Array.isArray(detail)) return result;
  for (const item of detail as FastApiValidationItem[]) {
    const field = item.loc?.[item.loc.length - 1];
    if (typeof field === "string" && !(field in result)) {
      result[field] = item.msg.replace(/^Value error, /, "");
    }
  }
  return result;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    });
  } catch {
    throw new ApiError(
      "network",
      "Can't reach the EstateAI server. Check your connection and that the backend is running.",
    );
  }

  if (response.ok) return (await response.json()) as T;

  let body: { detail?: unknown } = {};
  try {
    body = await response.json();
  } catch {
    /* non-JSON error body (e.g. a proxy 502 page) */
  }

  if (response.status === 422) {
    const fieldErrors = parseValidation(body.detail);
    throw new ApiError(
      "validation",
      "Some details were rejected by the server. Check the highlighted fields.",
      422,
      fieldErrors,
    );
  }
  if (response.status === 502 || response.status === 503 || response.status === 504) {
    throw new ApiError(
      "unavailable",
      "The prediction service is starting up or unavailable. Try again in a moment.",
      response.status,
    );
  }
  throw new ApiError("server", "The server hit an unexpected error. Try again.", response.status);
}

export const api = {
  predictPrice: (payload: PropertyPayload) =>
    request<PredictionResponse>("/predict/price", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  modelInfo: () => request<ModelInfo>("/model-info"),
};
