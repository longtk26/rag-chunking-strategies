"use client";

import Link from "next/link";
import { Checkbox } from "@/components/ui/checkbox";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { CiBar } from "@/components/shared/ci-bar";
import { MetricHelp } from "@/components/shared/metric-help";
import { StatusBadge } from "@/components/shared/status-badge";
import { datasetLabel, fmt3, int, relativeTime } from "@/lib/format";
import { cn } from "@/lib/utils";
import { useCompareIds, useToggleCompare } from "@/store/ui-store";
import type { TEvalRun } from "@/types/api";
import { hasMetrics } from "../hooks/use-runs";
import { DeleteRunButton } from "./delete-run-button";
import { RunStrategyLabel } from "./run-config";

type RunsTableProps = { runs: TEvalRun[]; compact?: boolean };

export function RunsTable({ runs, compact = false }: RunsTableProps) {
  const compareIds = useCompareIds();
  const toggleCompare = useToggleCompare();

  return (
    <div className="overflow-x-auto rounded-lg border">
      <Table className="tabular">
        <TableHeader>
          <TableRow>
            {!compact && <TableHead className="w-10"><span className="sr-only">Compare</span></TableHead>}
            <TableHead className="w-14">Run</TableHead>
            <TableHead>Dataset</TableHead>
            <TableHead>Strategy</TableHead>
            {!compact && <TableHead>Retrieval</TableHead>}
            <TableHead className="min-w-44">
              <span className="inline-flex items-center gap-1">Recall [95% CI] <MetricHelp metric="recall" /></span>
            </TableHead>
            <TableHead className="text-right">
              <span className="inline-flex items-center gap-1">Complete <MetricHelp metric="complete" /></span>
            </TableHead>
            {!compact && (
              <>
                <TableHead className="text-right">
                  <span className="inline-flex items-center gap-1">Precision <MetricHelp metric="precision" /></span>
                </TableHead>
                <TableHead className="text-right">Chunk chars</TableHead>
                <TableHead className="text-right">Chars read</TableHead>
              </>
            )}
            <TableHead>Status</TableHead>
            {!compact && <TableHead className="w-10"><span className="sr-only">Actions</span></TableHead>}
          </TableRow>
        </TableHeader>
        <TableBody>
          {runs.map((run) => {
            const m = hasMetrics(run) ? run.metrics : undefined;
            const picked = compareIds.includes(run.id);
            return (
              <TableRow key={run.id} data-state={picked ? "selected" : undefined}>
                {!compact && (
                  <TableCell>
                    <Checkbox
                      checked={picked}
                      disabled={!m}
                      onCheckedChange={() => toggleCompare(run.id)}
                      aria-label={`Pick run ${run.id} to compare`}
                    />
                  </TableCell>
                )}
                <TableCell>
                  <Link href={`/runs/${run.id}`} className="font-medium text-primary underline-offset-4 hover:underline">
                    #{run.id}
                  </Link>
                </TableCell>
                <TableCell className="whitespace-nowrap">
                  {datasetLabel(run.dataset)}
                  <div className="text-xs text-muted-foreground">{run.dataset.split("/")[0]}</div>
                </TableCell>
                <TableCell className="max-w-64">
                  <RunStrategyLabel run={run} />
                </TableCell>
                {!compact && (
                  <TableCell className="whitespace-nowrap">
                    {run.retriever} · k={run.k}
                    <div className="text-xs text-muted-foreground">{run.max_questions ?? "all"} q · seed {run.seed}</div>
                  </TableCell>
                )}
                <TableCell>
                  {m ? (
                    <div className="flex items-center gap-3">
                      <span className="w-11 font-medium">{fmt3(m.overall.recall)}</span>
                      <CiBar value={m.overall.recall} ci={m.overall.recall_ci} className="w-24" />
                    </div>
                  ) : (
                    <span className="text-muted-foreground">–</span>
                  )}
                </TableCell>
                <TableCell className="text-right">{fmt3(m?.overall.complete)}</TableCell>
                {!compact && (
                  <>
                    <TableCell className="text-right">{fmt3(m?.overall.precision)}</TableCell>
                    <TableCell className="text-right">{int(m?.chunks.text_chars_mean)}</TableCell>
                    <TableCell className="text-right">{int(m?.overall.retrieved_chars)}</TableCell>
                  </>
                )}
                <TableCell className="whitespace-nowrap">
                  <StatusBadge status={run.status} progress={run.progress} />
                  <div className={cn("mt-0.5 text-xs text-muted-foreground")}>{relativeTime(run.created_at)}</div>
                </TableCell>
                {!compact && (
                  <TableCell>
                    <DeleteRunButton runId={run.id} />
                  </TableCell>
                )}
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
    </div>
  );
}
