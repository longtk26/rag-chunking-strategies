import { useMemo, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import type { TEvalRun } from "@/types/api";
import { sameSetup } from "./use-run-health";
import { useCompare, useRuns } from "./use-runs";

export type TVerdict = "b-better" | "a-better" | "unclear";
export type TQuestionFilter = "all" | "b-wins" | "a-wins" | "ties";

/** Paired-bootstrap rule from docs/evaluation.md: B is better when the CI of B − A is entirely above 0. */
export const verdictOf = (ci: [number, number]): TVerdict => (ci[0] > 0 ? "b-better" : ci[1] < 0 ? "a-better" : "unclear");

/** Lists the settings that differ between two runs (what the comparison actually tests). */
function configDiff(a: TEvalRun, b: TEvalRun) {
  const rows: { key: string; a: string; b: string }[] = [];
  const add = (key: string, va: unknown, vb: unknown) => {
    const [sa, sb] = [JSON.stringify(va ?? null), JSON.stringify(vb ?? null)];
    if (sa !== sb) rows.push({ key, a: sa.replace(/^"|"$/g, ""), b: sb.replace(/^"|"$/g, "") });
  };
  add("strategy", a.strategy, b.strategy);
  for (const k of new Set([...Object.keys(a.strategy_params), ...Object.keys(b.strategy_params)])) add(k, a.strategy_params[k], b.strategy_params[k]);
  add("retriever", a.retriever, b.retriever);
  add("k", a.k, b.k);
  add("max_questions", a.max_questions, b.max_questions);
  add("seed", a.seed, b.seed);
  return rows;
}

export function useCompareView() {
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const a = Number(params.get("a")) || undefined;
  const b = Number(params.get("b")) || undefined;
  const [filter, setFilter] = useState<TQuestionFilter>("all");

  const runs = useRuns({ status: "completed", limit: 200 });
  const compare = useCompare(a, b);

  const setRun = (which: "a" | "b", id: string) => {
    const next = new URLSearchParams(params.toString());
    next.set(which, id);
    router.replace(`${pathname}?${next.toString()}`, { scroll: false });
  };
  const swap = () => a && b && router.replace(`${pathname}?a=${b}&b=${a}`, { scroll: false });

  const all = runs.data?.items ?? [];
  const runA = all.find((r) => r.id === a);
  // B choices: runs on the same dataset as A (only those share questions)
  const optionsA = all.map((r) => ({ value: String(r.id), label: `#${r.id} ${r.strategy} · ${r.dataset.split("/")[1]}` }));
  const optionsB = all
    .filter((r) => !runA || r.dataset === runA.dataset)
    .map((r) => ({
      value: String(r.id),
      label: `#${r.id} ${r.strategy}`,
      hint: runA && r.id !== runA.id ? (sameSetup(r, runA) ? "same questions" : "different setup") : undefined,
      disabled: r.id === a,
    }));

  const derived = useMemo(() => {
    const d = compare.data;
    if (!d) return null;
    const [ra, rb] = d.runs;
    const questions = d.questions
      .map((q) => ({ ...q, diff: q.recall[1] - q.recall[0] }))
      .sort((x, y) => Math.abs(y.diff) - Math.abs(x.diff));
    const filtered = questions.filter((q) =>
      filter === "all" ? true : filter === "b-wins" ? q.diff > 0 : filter === "a-wins" ? q.diff < 0 : q.diff === 0,
    );
    const budget = "overall" in ra.metrics && "overall" in rb.metrics ? rb.metrics.overall.retrieved_chars / ra.metrics.overall.retrieved_chars : 1;
    const sizes = "chunks" in ra.metrics && "chunks" in rb.metrics ? [ra.metrics.chunks.text_chars_mean, rb.metrics.chunks.text_chars_mean] : [0, 0];
    return { ra, rb, diff: configDiff(ra, rb), questions: filtered, totalQuestions: questions.length, budget, sizes, comparable: sameSetup(ra, rb) };
  }, [compare.data, filter]);

  return { a, b, setRun, swap, runs, compare, derived, optionsA, optionsB, filter, setFilter };
}
