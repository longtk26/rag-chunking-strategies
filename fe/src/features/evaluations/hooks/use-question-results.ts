import { useCallback } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import type { TOutcome, TQuestionSort } from "@/types/api";
import { useRunQuestions } from "./use-runs";

export const PAGE_SIZE = 20;
const OUTCOMES: TOutcome[] = ["miss", "partial", "hit", "complete", "unanswerable"];
const SORTS: TQuestionSort[] = ["recall_asc", "recall_desc", "rank_asc", "id"];

/** Question table state lives in the URL, so going to a question and back keeps the filters. */
export function useQuestionResults(runId: number, enabled: boolean) {
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();

  const type = params.get("type") ?? "all";
  const outcomeParam = params.get("outcome") as TOutcome | null;
  const outcome = outcomeParam && OUTCOMES.includes(outcomeParam) ? outcomeParam : "all";
  const sortParam = params.get("sort") as TQuestionSort | null;
  const sort = sortParam && SORTS.includes(sortParam) ? sortParam : "recall_asc";
  const page = Math.max(0, Number(params.get("page") ?? 0) || 0);

  const set = useCallback(
    (patch: Record<string, string | number>) => {
      const next = new URLSearchParams(params.toString());
      for (const [k, v] of Object.entries(patch)) {
        if (v === "all" || v === "" || (k === "page" && v === 0) || (k === "sort" && v === "recall_asc")) next.delete(k);
        else next.set(k, String(v));
      }
      if (!("page" in patch)) next.delete("page");
      const qs = next.toString();
      router.replace(qs ? `${pathname}?${qs}` : pathname, { scroll: false });
    },
    [params, pathname, router],
  );

  const query = useRunQuestions(
    runId,
    {
      type: type === "all" ? undefined : type,
      outcome: outcome === "all" ? undefined : outcome,
      sort,
      offset: page * PAGE_SIZE,
      limit: PAGE_SIZE,
    },
    enabled,
  );

  const total = query.data?.total ?? 0;
  return {
    query,
    type,
    outcome,
    sort,
    page,
    pageCount: Math.max(1, Math.ceil(total / PAGE_SIZE)),
    total,
    setType: (v: string) => set({ type: v }),
    setOutcome: (v: string) => set({ outcome: v }),
    setSort: (v: string) => set({ sort: v }),
    setPage: (v: number) => set({ page: v }),
    /** query string to carry into the question page and back */
    search: params.toString(),
  };
}
