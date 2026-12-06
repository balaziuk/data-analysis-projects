import { t } from "../strings";
import type {
  ForecastRequest,
  ForecastResponse,
  HistoryResponse,
  MetricsResponse,
  Store,
  Summary,
} from "../types";

const BASE_URL = (import.meta.env.VITE_API_URL ?? "/api").replace(/\/$/, "");

export type ApiErrorKind = "network" | "validation" | "unavailable" | "server";

export class ApiError extends Error {
  readonly kind: ApiErrorKind;
  readonly status: number | null;

  constructor(kind: ApiErrorKind, message: string, status: number | null = null) {
    super(message);
    this.name = "ApiError";
    this.kind = kind;
    this.status = status;
  }
}

interface ValidationItem {
  loc: (string | number)[];
  msg: string;
}

function validationMessage(detail: unknown): string {
  if (!Array.isArray(detail) || detail.length === 0) return t.errors.validation;
  const first = detail[0] as ValidationItem;
  return `${t.errors.validation} ${first.loc?.join(".") ?? ""}: ${first.msg}`;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    });
  } catch {
    throw new ApiError("network", t.errors.network);
  }

  if (response.ok) return (await response.json()) as T;

  let body: { detail?: unknown } = {};
  try {
    body = await response.json();
  } catch {
    /* non-JSON error body (e.g. a proxy 502 page) */
  }
  if (response.status === 422) throw new ApiError("validation", validationMessage(body.detail), 422);
  if ([502, 503, 504].includes(response.status)) throw new ApiError("unavailable", t.errors.unavailable, response.status);
  throw new ApiError("server", t.errors.server, response.status);
}

export const api = {
  stores: () => request<Store[]>("/stores"),
  families: () => request<string[]>("/families"),
  history: (store: number, family: string) =>
    request<HistoryResponse>(`/history?store=${store}&family=${encodeURIComponent(family)}`),
  forecast: (body: ForecastRequest) =>
    request<ForecastResponse>("/forecast", { method: "POST", body: JSON.stringify(body) }),
  metrics: () => request<MetricsResponse>("/metrics"),
  summary: () => request<Summary>("/summary"),
};
