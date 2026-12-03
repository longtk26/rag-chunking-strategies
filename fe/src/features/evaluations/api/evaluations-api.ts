import { apiClient, seg } from "@/lib/api-client";
import type {
  TCompareResponse,
  TCreateRunRequest,
  TEvalRun,
  TLeaderboardCell,
  TOutcome,
  TPage,
  TQuestionDetail,
  TQuestionResult,
  TQuestionSort,
} from "@/types/api";

export type TRunFilters = { dataset?: string; strategy?: string; status?: string; offset?: number; limit?: number };
export type TQuestionFilters = { type?: string; outcome?: TOutcome; sort: TQuestionSort; offset: number; limit: number };

export const fetchRuns = (filters: TRunFilters) => apiClient.get<TPage<TEvalRun>>("/evaluations", filters);
export const fetchRun = (id: number) => apiClient.get<TEvalRun>(`/evaluations/${id}`);
export const createRun = (body: TCreateRunRequest) => apiClient.post<TEvalRun>("/evaluations", body);
export const deleteRun = (id: number) => apiClient.delete(`/evaluations/${id}`);

export const fetchQuestionResults = (id: number, filters: TQuestionFilters) =>
  apiClient.get<TPage<TQuestionResult>>(`/evaluations/${id}/questions`, filters);

export const fetchQuestionDetail = (id: number, questionId: string) =>
  apiClient.get<TQuestionDetail>(`/evaluations/${id}/questions/${seg(questionId)}`);

export const fetchLeaderboard = (retriever?: string, k?: number) =>
  apiClient.get<TLeaderboardCell[]>("/evaluations/leaderboard", { retriever, k });

export const fetchCompare = (a: number, b: number) =>
  apiClient.get<TCompareResponse>("/evaluations/compare", { ids: `${a},${b}` });
