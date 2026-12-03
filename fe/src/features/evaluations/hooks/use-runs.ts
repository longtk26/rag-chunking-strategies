import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import type { TCreateRunRequest, TEvalRun, TRunMetrics } from "@/types/api";
import {
  createRun,
  deleteRun,
  fetchCompare,
  fetchLeaderboard,
  fetchQuestionDetail,
  fetchQuestionResults,
  fetchRun,
  fetchRuns,
  type TQuestionFilters,
  type TRunFilters,
} from "../api/evaluations-api";
import { evalKeys } from "../query-keys";

const isActive = (run: TEvalRun) => run.status === "pending" || run.status === "running";

/** A completed run has full metrics; narrows the `{}` a pending run carries. */
export const hasMetrics = (run: TEvalRun): run is TEvalRun & { metrics: TRunMetrics } =>
  run.status === "completed" && "overall" in run.metrics;

export function useRuns(filters: TRunFilters = {}) {
  return useQuery({
    queryKey: evalKeys.list(filters),
    queryFn: () => fetchRuns(filters),
    placeholderData: keepPreviousData,
    // keep polling while any listed run is still going
    refetchInterval: (q) => (q.state.data?.items.some(isActive) ? 1500 : false),
  });
}

export function useRun(id: number) {
  const queryClient = useQueryClient();
  return useQuery({
    queryKey: evalKeys.detail(id),
    queryFn: async () => {
      const run = await fetchRun(id);
      if (!isActive(run)) queryClient.invalidateQueries({ queryKey: evalKeys.lists() });
      return run;
    },
    enabled: Number.isFinite(id),
    refetchInterval: (q) => (q.state.data && isActive(q.state.data) ? 1000 : false),
  });
}

export function useRunQuestions(id: number, filters: TQuestionFilters, enabled = true) {
  return useQuery({
    queryKey: evalKeys.questions(id, filters),
    queryFn: () => fetchQuestionResults(id, filters),
    placeholderData: keepPreviousData,
    enabled,
  });
}

export function useQuestionDetail(id: number, questionId: string) {
  return useQuery({
    queryKey: evalKeys.question(id, questionId),
    queryFn: () => fetchQuestionDetail(id, questionId),
    staleTime: Infinity, // a finished run never changes
  });
}

export function useLeaderboard(retriever?: string, k?: number) {
  return useQuery({ queryKey: evalKeys.leaderboard(retriever, k), queryFn: () => fetchLeaderboard(retriever, k) });
}

export function useCompare(a: number | undefined, b: number | undefined) {
  return useQuery({
    queryKey: evalKeys.compare(a ?? 0, b ?? 0),
    queryFn: () => fetchCompare(a!, b!),
    enabled: !!a && !!b && a !== b,
    staleTime: Infinity,
  });
}

export function useCreateRun() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: TCreateRunRequest) => createRun(body),
    onSuccess: (run) => {
      queryClient.setQueryData(evalKeys.detail(run.id), run);
      queryClient.invalidateQueries({ queryKey: evalKeys.lists() });
    },
  });
}

export function useDeleteRun() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => deleteRun(id),
    onSuccess: (_, id) => {
      queryClient.removeQueries({ queryKey: evalKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: evalKeys.all });
      toast.success(`Run #${id} deleted`);
    },
    onError: (e) => toast.error(e.message),
  });
}
