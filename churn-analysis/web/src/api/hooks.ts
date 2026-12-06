import { useMutation, useQuery } from "@tanstack/react-query";
import { api, ApiError } from "./client";

// Artifacts only change on redeploy, so server data never goes stale within a session.
const STATIC = { staleTime: Infinity, gcTime: Infinity } as const;

const retry = (failureCount: number, error: Error) =>
  failureCount < 2 && !(error instanceof ApiError && error.kind === "validation");

export const useSummary = () => useQuery({ queryKey: ["summary"], queryFn: api.summary, retry, ...STATIC });

export const useMetrics = () => useQuery({ queryKey: ["metrics"], queryFn: api.metrics, retry, ...STATIC });

export const useFeatureImportance = () =>
  useQuery({ queryKey: ["feature-importance"], queryFn: api.featureImportance, retry, ...STATIC });

export const usePredict = () => useMutation({ mutationFn: api.predict });

export const usePredictBatch = () => useMutation({ mutationFn: api.predictBatch });
