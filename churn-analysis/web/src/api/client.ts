import { t } from "../strings";
import type { BatchResponse, CustomerRequest, FeatureImportance, MetricsResponse, PredictResponse, Summary } from "../types";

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
    response = await fetch(`${BASE_URL}${path}`, init);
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
  if (response.status === 413) throw new ApiError("validation", t.errors.tooLarge, 413);
  if ([502, 503, 504].includes(response.status)) throw new ApiError("unavailable", t.errors.unavailable, response.status);
  throw new ApiError("server", t.errors.server, response.status);
}

export const api = {
  summary: () => request<Summary>("/summary"),
  metrics: () => request<MetricsResponse>("/metrics"),
  featureImportance: () => request<FeatureImportance[]>("/feature-importance"),
  predict: (customer: CustomerRequest) =>
    request<PredictResponse>("/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(customer),
    }),
  predictBatch: (file: File) => {
    // No Content-Type header: the browser sets it with the multipart boundary.
    const form = new FormData();
    form.append("file", file);
    return request<BatchResponse>("/predict/batch", { method: "POST", body: form });
  },
};
