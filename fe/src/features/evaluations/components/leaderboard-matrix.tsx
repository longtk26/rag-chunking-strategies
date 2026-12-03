"use client";

import Link from "next/link";
import { Crosshair, Plus, Star, TriangleAlert } from "lucide-react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { ErrorState } from "@/components/shared/error-state";
import { FilterBar, FilterField } from "@/components/shared/filter-bar";
import { MetricHelp } from "@/components/shared/metric-help";
import { OptionSelect } from "@/components/shared/option-select";
import { Segmented } from "@/components/shared/segmented";
import { useRetrievers } from "@/features/strategies/hooks/use-strategies";
import { fmt3, signed } from "@/lib/format";
import { METRICS } from "@/lib/metrics";
import { cn } from "@/lib/utils";
import { useSetLeaderboardMetric } from "@/store/ui-store";
import type { TStrategy } from "@/types/api";
import { useLeaderboardMatrix, type TMatrixCell } from "../hooks/use-leaderboard-matrix";
import { HEAT_STEPS, heatClass } from "./heat-scale";

const METRIC_OPTIONS = (["recall", "complete", "mrr", "precision", "iou"] as const).map((m) => ({ value: m, label: METRICS[m].label }));

export function LeaderboardMatrix() {
  const m = useLeaderboardMatrix();
  const setMetric = useSetLeaderboardMetric();
  const retrievers = useRetrievers();

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-1.5">
          Best {METRICS[m.metric].label.toLowerCase()} per dataset and strategy <MetricHelp metric={m.metric} />
        </CardTitle>
        <CardDescription>
          Each cell is the best run so far. Click a cell to open it, or an empty cell to start that run.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <FilterBar>
          <FilterField label="Metric">
            <Segmented aria-label="Metric" value={m.metric} onChange={setMetric} options={METRIC_OPTIONS} />
          </FilterField>
          <FilterField label="Retriever">
            <OptionSelect
              aria-label="Retriever"
              value={m.retriever}
              onChange={m.setRetriever}
              options={[{ value: "all", label: "Any retriever" }, ...(retrievers.data ?? []).map((r) => ({ value: r.name, label: r.title }))]}
            />
          </FilterField>
          <FilterField label="k">
            <OptionSelect
              aria-label="k"
              className="min-w-24"
              value={m.k}
              onChange={m.setK}
              options={[{ value: "all", label: "Any k" }, ...m.ks.map((k) => ({ value: String(k), label: `k = ${k}` }))]}
            />
          </FilterField>
          <FilterField label="Datasets">
            <Segmented
              aria-label="Dataset tier"
              value={m.tier}
              onChange={m.setTier}
              options={[
                { value: "large", label: "Large" },
                { value: "toy", label: "Toy" },
              ]}
            />
          </FilterField>
        </FilterBar>

        {m.mixedConfigs.length > 0 && (
          <Alert>
            <TriangleAlert />
            <AlertDescription>
              Cells mix {m.mixedConfigs.join(", ")}. Pick one retriever and one k so every cell is measured the same way.
            </AlertDescription>
          </Alert>
        )}

        {m.error ? (
          <ErrorState error={m.error} title="Could not load the leaderboard" />
        ) : m.isLoading ? (
          <Skeleton className="h-96 w-full" />
        ) : (
          <div className="overflow-x-auto rounded-lg border">
            <Table className="tabular">
              <TableHeader>
                <TableRow className="hover:bg-transparent">
                  <TableHead className="sticky left-0 z-10 min-w-48 bg-card">Dataset</TableHead>
                  {m.columns.map((s) => (
                    <StrategyHead key={s.name} strategy={s} />
                  ))}
                </TableRow>
              </TableHeader>
              <TableBody>
                {m.rows.map((row) => (
                  <TableRow key={row.dataset.key} className="hover:bg-transparent">
                    <TableCell className="sticky left-0 z-10 bg-card align-top">
                      <div className="font-medium">{row.dataset.name}</div>
                      <div className="text-xs text-muted-foreground">
                        {row.dataset.scope} scope · {row.dataset.questions.toLocaleString("en-US")} q
                      </div>
                    </TableCell>
                    {row.cells.map((c, i) => (
                      <TableCell key={m.columns[i].name} className="p-1">
                        <MatrixCell cell={c} strategy={m.columns[i]} datasetKey={row.dataset.key} scaleMax={m.scaleMax} />
                      </TableCell>
                    ))}
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}
        <Legend scaleMax={m.scaleMax} />
      </CardContent>
    </Card>
  );
}

function StrategyHead({ strategy }: { strategy: TStrategy }) {
  return (
    <TableHead className="min-w-28 align-bottom whitespace-normal">
      <Tooltip>
        <TooltipTrigger render={<span className={cn("block py-1 leading-tight", !strategy.implemented && "text-muted-foreground")} />}>
          {strategy.title}
          {!strategy.implemented && <span className="block text-[11px] font-normal">to build</span>}
        </TooltipTrigger>
        <TooltipContent className="max-w-xs">{strategy.summary}</TooltipContent>
      </Tooltip>
    </TableHead>
  );
}

type MatrixCellProps = { cell: TMatrixCell; strategy: TStrategy; datasetKey: string; scaleMax: number };

function MatrixCell({ cell, strategy, datasetKey, scaleMax }: MatrixCellProps) {
  const targetMark = cell.isTarget && (
    <Crosshair className="absolute top-1 right-1 size-3 opacity-70" aria-label="Built for this dataset" />
  );
  if (cell.value === undefined || !cell.cell) {
    const base = "relative flex h-14 items-center justify-center rounded-md border border-dashed text-xs text-muted-foreground";
    if (!strategy.implemented) return <div className={cn(base, "opacity-50")}>{targetMark}–</div>;
    return (
      <Link
        href={`/runs/new?dataset=${encodeURIComponent(datasetKey)}&strategy=${strategy.name}`}
        className={cn(base, "hover:border-primary hover:text-primary focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none")}
        aria-label={`Run ${strategy.title} on ${datasetKey}`}
      >
        {targetMark}
        <Plus className="size-3.5" />
      </Link>
    );
  }
  const run = cell.cell;
  return (
    <Tooltip>
      <TooltipTrigger
        render={
          <Link
            href={`/runs/${run.run_id}`}
            className={cn(
              "relative flex h-14 flex-col items-center justify-center rounded-md transition-shadow hover:ring-2 hover:ring-ring focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none",
              heatClass(cell.value, scaleMax),
              cell.isBest && "ring-2 ring-foreground/70",
            )}
          />
        }
      >
        {targetMark}
        <span className="flex items-center gap-0.5 text-sm font-semibold">
          {cell.isBest && <Star className="size-3 fill-current" aria-label="Best in row" />}
          {fmt3(cell.value)}
        </span>
        {cell.deltaVsBaseline !== undefined && (
          <span className="text-[11px] opacity-80">{signed(cell.deltaVsBaseline)} vs fixed</span>
        )}
      </TooltipTrigger>
      <TooltipContent className="tabular">
        <div className="font-medium">
          Run #{run.run_id} · {run.retriever} · k={run.k} · {run.questions} questions
        </div>
        <div className="mt-1 grid grid-cols-[auto_auto] gap-x-3 font-mono text-xs">
          <span>recall</span>
          <span>{fmt3(run.recall)}</span>
          <span>complete</span>
          <span>{fmt3(run.complete)}</span>
          <span>mrr</span>
          <span>{fmt3(run.mrr)}</span>
          <span>precision</span>
          <span>{fmt3(run.precision)}</span>
          <span>iou</span>
          <span>{fmt3(run.iou)}</span>
        </div>
      </TooltipContent>
    </Tooltip>
  );
}

function Legend({ scaleMax }: { scaleMax: number }) {
  return (
    <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-xs text-muted-foreground">
      <div className="flex items-center gap-2">
        <span className="tabular">0</span>
        <div className="flex overflow-hidden rounded-sm">
          {HEAT_STEPS.map((s) => (
            <span key={s} className={cn("h-3 w-6", s.split(" ")[0])} />
          ))}
        </div>
        <span className="tabular">{fmt3(scaleMax)}</span>
      </div>
      <span className="flex items-center gap-1">
        <Star className="size-3 fill-current" /> best in row
      </span>
      <span className="flex items-center gap-1">
        <Crosshair className="size-3" /> the strategy&apos;s target dataset
      </span>
      <span>“+0.05 vs fixed” = difference from the fixed-size cell in the same row</span>
    </div>
  );
}
