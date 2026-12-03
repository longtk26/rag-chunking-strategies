import type { TQuestionFilters, TRunFilters } from "./api/evaluations-api";

export const evalKeys = {
  all: ["evaluations"] as const,
  lists: () => [...evalKeys.all, "list"] as const,
  list: (filters: TRunFilters) => [...evalKeys.lists(), filters] as const,
  details: () => [...evalKeys.all, "detail"] as const,
  detail: (id: number) => [...evalKeys.details(), id] as const,
  questions: (id: number, filters: TQuestionFilters) => [...evalKeys.detail(id), "questions", filters] as const,
  question: (id: number, questionId: string) => [...evalKeys.detail(id), "question", questionId] as const,
  leaderboard: (retriever?: string, k?: number) => [...evalKeys.all, "leaderboard", { retriever, k }] as const,
  compare: (a: number, b: number) => [...evalKeys.all, "compare", a, b] as const,
};
