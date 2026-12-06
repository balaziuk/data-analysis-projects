import { keepPreviousData, useQuery } from "@tanstack/react-query";
import type { ForecastRequest } from "../types";
import { api, ApiError } from "./client";

// Artifacts only change on redeploy, so server data never goes stale within a session.
const STATIC = { staleTime: Infinity, gcTime: Infinity } as const;

const retry = (failureCount: number, error: Error) =>
  failureCount < 2 && !(error instanceof ApiError && error.kind === "validation");

export const useStores = () => useQuery({ queryKey: ["stores"], queryFn: api.stores, retry, ...STATIC });

export const useFamilies = () => useQuery({ queryKey: ["families"], queryFn: api.families, retry, ...STATIC });

export const useMetrics = () => useQuery({ queryKey: ["metrics"], queryFn: api.metrics, retry, ...STATIC });

export const useSummary = () => useQuery({ queryKey: ["summary"], queryFn: api.summary, retry, ...STATIC });

export function useHistory(store: number | null, family: string | null) {
  return useQuery({
    queryKey: ["history", store, family],
    queryFn: () => api.history(store as number, family as string),
    enabled: store !== null && family !== null,
    placeholderData: keepPreviousData,
    retry,
    ...STATIC,
  });
}

/** POST /forecast is idempotent, so it is cached like a query and refetched when inputs change. */
export function useForecast(params: ForecastRequest | null) {
  return useQuery({
    queryKey: ["forecast", params],
    queryFn: () => api.forecast(params as ForecastRequest),
    enabled: params !== null,
    placeholderData: keepPreviousData,
    retry,
    ...STATIC,
  });
}
