import { useState } from "react";
import { useDatasets } from "@/features/datasets/hooks/use-datasets";
import { useStrategies } from "@/features/strategies/hooks/use-strategies";
import { useRuns } from "./use-runs";

const PAGE_SIZE = 25;
const ALL = "all";

export function useRunsView() {
  const [dataset, setDataset] = useState(ALL);
  const [strategy, setStrategy] = useState(ALL);
  const [status, setStatus] = useState(ALL);
  const [page, setPage] = useState(0);

  const runs = useRuns({
    dataset: dataset === ALL ? undefined : dataset,
    strategy: strategy === ALL ? undefined : strategy,
    status: status === ALL ? undefined : status,
    offset: page * PAGE_SIZE,
    limit: PAGE_SIZE,
  });
  const datasets = useDatasets();
  const strategies = useStrategies();

  const resetting = <T,>(set: (v: T) => void) => (v: T) => {
    set(v);
    setPage(0);
  };

  const total = runs.data?.total ?? 0;
  return {
    runs,
    filters: {
      dataset,
      setDataset: resetting(setDataset),
      strategy,
      setStrategy: resetting(setStrategy),
      status,
      setStatus: resetting(setStatus),
    },
    options: {
      datasets: [{ value: ALL, label: "All datasets" }, ...(datasets.data ?? []).map((d) => ({ value: d.key, label: d.key }))],
      strategies: [{ value: ALL, label: "All strategies" }, ...(strategies.data ?? []).map((s) => ({ value: s.name, label: s.title }))],
      statuses: [ALL, "completed", "running", "pending", "failed"].map((s) => ({ value: s, label: s === ALL ? "Any status" : s })),
    },
    page,
    setPage,
    pageCount: Math.max(1, Math.ceil(total / PAGE_SIZE)),
    total,
  };
}
