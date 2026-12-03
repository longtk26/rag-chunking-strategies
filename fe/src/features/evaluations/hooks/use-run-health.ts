import { useMemo } from "react";
import type { TEvalRun, TRunMetrics } from "@/types/api";
import { useRuns } from "./use-runs";

export type THealthLevel = "good" | "warning" | "critical" | "info";
export type THealthCheck = { id: string; level: THealthLevel; title: string; detail: string; href?: string; hrefLabel?: string };

type TCompletedRun = TEvalRun & { metrics: TRunMetrics };

const BASELINE = { strategy: "fixed_size", size: 500, overlap: 50 };

/** True when two runs answered exactly the same questions with the same retrieval. */
export const sameSetup = (a: TEvalRun, b: TEvalRun) =>
  a.dataset === b.dataset && a.retriever === b.retriever && a.k === b.k && a.seed === b.seed && a.max_questions === b.max_questions;

const isBaseline = (r: TEvalRun) =>
  r.strategy === BASELINE.strategy &&
  r.strategy_params.size === BASELINE.size &&
  r.strategy_params.overlap === BASELINE.overlap &&
  (r.strategy_params.unit ?? "chars") === "chars";

/**
 * Automates the checklist of docs/evaluation.md for one completed run:
 * saturation, chunk-size sanity, interval width, and where it stands
 * against the fixed-size 500/50 baseline measured on the same questions.
 */
export function useRunHealth(run: TCompletedRun) {
  const siblings = useRuns({ dataset: run.dataset, status: "completed", limit: 200 });

  return useMemo(() => {
    const m = run.metrics;
    const checks: THealthCheck[] = [];
    const runs = siblings.data?.items ?? [];

    // 1. saturation: in document scope, k must stay well below chunks per document
    if (m.scope === "document") {
      const ratio = m.chunks.per_doc / run.k;
      checks.push(
        ratio < 2
          ? {
              id: "saturation",
              level: "critical",
              title: "Saturated: k is close to chunks per document",
              detail: `${m.chunks.per_doc.toFixed(1)} chunks per document and k=${run.k}: the retriever returns most of the document, so recall is high whatever the chunking. Lower k or use smaller chunks.`,
            }
          : ratio < 5
            ? {
                id: "saturation",
                level: "warning",
                title: "Close to saturation",
                detail: `${m.chunks.per_doc.toFixed(1)} chunks per document for k=${run.k}. Differences between strategies may be compressed; try a smaller k.`,
              }
            : {
                id: "saturation",
                level: "good",
                title: "Not saturated",
                detail: `${m.chunks.per_doc.toFixed(1)} chunks per document is well above k=${run.k}.`,
              },
      );
    } else {
      checks.push({
        id: "saturation",
        level: "good",
        title: "Corpus scope",
        detail: `Every question searches all ${m.counts.docs_indexed.toLocaleString("en-US")} documents, so saturation is not a concern.`,
      });
    }

    // 2. chunk size: mean close to the request, no runaway p95
    const requested = Number(run.strategy_params.size ?? run.strategy_params.chunk_size ?? NaN);
    const unitChars = (run.strategy_params.unit ?? "chars") === "chars";
    if (Number.isFinite(requested) && unitChars) {
      const share = m.chunks.text_chars_mean / requested;
      checks.push({
        id: "size",
        level: share < 0.6 || m.chunks.text_chars_max > requested * 1.5 ? "warning" : "good",
        title: `Mean chunk ${Math.round(m.chunks.text_chars_mean)} chars for a ${requested} limit`,
        detail:
          share < 0.6
            ? "Chunks are much smaller than asked. When you compare with another strategy, match the actual mean size, not the setting."
            : m.chunks.text_chars_max > requested * 1.5
              ? `The largest chunk is ${m.chunks.text_chars_max} chars: some pieces escape the limit.`
              : `p95 ${Math.round(m.chunks.text_chars_p95)}, max ${m.chunks.text_chars_max}. Sizes look sane.`,
      });
    } else {
      checks.push({
        id: "size",
        level: m.chunks.text_chars_p95 > m.chunks.text_chars_mean * 4 ? "warning" : "info",
        title: `Mean chunk ${Math.round(m.chunks.text_chars_mean)} chars`,
        detail: `p50 ${Math.round(m.chunks.text_chars_p50)}, p95 ${Math.round(m.chunks.text_chars_p95)}, max ${m.chunks.text_chars_max}. Compare strategies at a similar mean size.`,
      });
    }

    // 3. interval width: is N big enough to tell strategies apart?
    const rci = m.overall.recall_ci;
    if (rci) {
      const width = rci[1] - rci[0];
      checks.push({
        id: "ci",
        level: width > 0.12 ? "warning" : "good",
        title: `Recall interval ±${(width / 2).toFixed(3)}`,
        detail:
          width > 0.12
            ? `Wide: differences under ~${width.toFixed(2)} are noise. About 4× the questions halves the interval.`
            : `${m.overall.n} answerable questions give a usable interval. Use Compare for close calls.`,
      });
    }

    // 4. against the baseline measured on the same questions
    const baseline = runs.find((r) => r.id !== run.id && isBaseline(r) && sameSetup(r, run) && "overall" in r.metrics) as
      | TCompletedRun
      | undefined;
    if (isBaseline(run)) {
      checks.push({ id: "baseline", level: "info", title: "This run is the baseline", detail: "Fixed-size 500/50: the bar other strategies should clear on this dataset." });
    } else if (!baseline) {
      checks.push({
        id: "baseline",
        level: "info",
        title: "No baseline on the same questions",
        detail: `Run fixed_size size=500 overlap=50 with ${run.retriever}, k=${run.k}, ${run.max_questions ?? "all"} questions, seed ${run.seed} to compare.`,
        href: `/runs/new?dataset=${encodeURIComponent(run.dataset)}&strategy=fixed_size&retriever=${run.retriever}&k=${run.k}&n=${run.max_questions ?? ""}&seed=${run.seed}&label=baseline`,
        hrefLabel: "Start baseline run",
      });
    } else {
      const d = m.overall.recall - baseline.metrics.overall.recall;
      const bci = baseline.metrics.overall.recall_ci;
      const overlap = rci && bci ? rci[0] <= bci[1] && bci[0] <= rci[1] : true;
      checks.push({
        id: "baseline",
        level: overlap ? "info" : d > 0 ? "good" : "critical",
        title: `Recall ${d >= 0 ? "+" : "−"}${Math.abs(d).toFixed(3)} vs baseline #${baseline.id}`,
        detail: overlap
          ? "The confidence intervals overlap: not settled yet. The paired comparison is the real test."
          : d > 0
            ? "Intervals don't overlap: very likely a real improvement. Check it reads a similar number of characters."
            : "Intervals don't overlap: very likely worse than the baseline.",
        href: `/compare?a=${baseline.id}&b=${run.id}`,
        hrefLabel: "Paired comparison",
      });
    }

    const cheaper = baseline ? m.overall.retrieved_chars / baseline.metrics.overall.retrieved_chars : undefined;
    if (cheaper !== undefined && Math.abs(cheaper - 1) > 0.25) {
      checks.push({
        id: "budget",
        level: "warning",
        title: `Reads ${cheaper.toFixed(1)}× the baseline's characters`,
        detail: `${Math.round(m.overall.retrieved_chars)} vs ${Math.round(baseline!.metrics.overall.retrieved_chars)} chars per question. A recall gain may just be "read more". Compare at a similar budget (adjust k or size).`,
      });
    }

    return { checks, baseline, loading: siblings.isLoading };
  }, [run, siblings.data, siblings.isLoading]);
}
