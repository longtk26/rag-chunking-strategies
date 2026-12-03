import { useMemo, useState } from "react";
import { useDatasets } from "@/features/datasets/hooks/use-datasets";
import { useStrategies } from "@/features/strategies/hooks/use-strategies";
import { useLeaderboardMetric } from "@/store/ui-store";
import type { TDataset, TLeaderboardCell, TStrategy } from "@/types/api";
import { useLeaderboard } from "./use-runs";

export type TMatrixCell = {
  cell?: TLeaderboardCell;
  value?: number;
  /** value minus the fixed_size cell of the same row (the baseline) */
  deltaVsBaseline?: number;
  isBest: boolean;
  isTarget: boolean; // this strategy was built for this dataset
};

export type TMatrixRow = { dataset: TDataset; cells: TMatrixCell[] };

export const BASELINE_STRATEGY = "fixed_size";

/** Builds the dataset × strategy grid shown on the leaderboard. */
export function useLeaderboardMatrix() {
  const metric = useLeaderboardMetric();
  const [retriever, setRetriever] = useState<string>("all");
  const [k, setK] = useState<string>("all");
  const [tier, setTier] = useState<"large" | "toy">("large");

  const board = useLeaderboard(retriever === "all" ? undefined : retriever, k === "all" ? undefined : Number(k));
  const datasets = useDatasets();
  const strategies = useStrategies();

  const result = useMemo(() => {
    const cells = board.data ?? [];
    // implemented strategies first, then the ones still to build; whole_document last (it is a sanity check)
    const columns: TStrategy[] = [...(strategies.data ?? [])].sort(
      (a, b) =>
        Number(b.implemented) - Number(a.implemented) ||
        Number(a.name === "whole_document") - Number(b.name === "whole_document") ||
        a.target_dataset.localeCompare(b.target_dataset),
    );
    const byKey = new Map(cells.map((c) => [`${c.dataset}|${c.strategy}`, c]));
    const rows: TMatrixRow[] = (datasets.data ?? [])
      .filter((d) => d.tier === tier)
      .map((dataset) => {
        const base = byKey.get(`${dataset.key}|${BASELINE_STRATEGY}`);
        const values = columns.map((s) => byKey.get(`${dataset.key}|${s.name}`)?.[metric]);
        const best = Math.max(...values.filter((v): v is number => v !== undefined), -1);
        return {
          dataset,
          cells: columns.map((s, i) => {
            const cell = byKey.get(`${dataset.key}|${s.name}`);
            const value = values[i];
            return {
              cell,
              value,
              deltaVsBaseline: value !== undefined && base && s.name !== BASELINE_STRATEGY ? value - base[metric] : undefined,
              // whole_document always "wins" recall; never crown it
              isBest: value !== undefined && value === best && s.name !== "whole_document" && values.filter((v) => v !== undefined).length > 1,
              isTarget: s.target_dataset === dataset.name,
            };
          }),
        };
      });
    // colour scale: 0..1 for bounded "coverage" metrics, 0..max observed for precision and IoU
    const observed = cells.map((c) => c[metric]);
    const scaleMax = metric === "precision" || metric === "iou" ? Math.max(0.05, ...observed) : 1;
    const configs = new Set(cells.map((c) => `${c.retriever} k=${c.k}`));
    const ks = [...new Set(cells.map((c) => c.k))].sort((a, b) => a - b);
    return { columns, rows, scaleMax, mixedConfigs: configs.size > 1 ? [...configs] : [], ks };
  }, [board.data, datasets.data, strategies.data, metric, tier]);

  return {
    ...result,
    metric,
    retriever,
    setRetriever,
    k,
    setK,
    tier,
    setTier,
    isLoading: board.isLoading || datasets.isLoading || strategies.isLoading,
    error: board.error ?? datasets.error ?? strategies.error,
  };
}
