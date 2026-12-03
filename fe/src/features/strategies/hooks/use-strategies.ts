import { useQuery } from "@tanstack/react-query";
import { fetchRetrievers, fetchStrategies } from "../api/strategies-api";
import { strategyKeys } from "../query-keys";

/** Strategies change when you implement one and restart the API, so refetch on focus. */
export function useStrategies() {
  return useQuery({ queryKey: strategyKeys.list(), queryFn: fetchStrategies, staleTime: 10_000 });
}

export function useStrategyMap() {
  const query = useStrategies();
  const map = new Map((query.data ?? []).map((s) => [s.name, s]));
  return { ...query, map };
}

export function useRetrievers() {
  return useQuery({ queryKey: strategyKeys.retrievers(), queryFn: fetchRetrievers, staleTime: Infinity });
}
