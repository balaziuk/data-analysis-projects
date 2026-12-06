import { useMutation, useQuery } from "@tanstack/react-query";
import { api, ApiError } from "./client";

export function usePredictPrice() {
  return useMutation({ mutationFn: api.predictPrice });
}

export function useModelInfo() {
  return useQuery({
    queryKey: ["model-info"],
    queryFn: api.modelInfo,
    staleTime: 5 * 60 * 1000,
    retry: (failureCount, error) =>
      failureCount < 2 && !(error instanceof ApiError && error.kind === "validation"),
  });
}
