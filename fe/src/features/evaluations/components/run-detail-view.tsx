"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { CircleX, RotateCcw } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Container } from "@/components/layout/container";
import { PageHeader } from "@/components/layout/page-header";
import { Stack } from "@/components/layout/stack";
import { ErrorState } from "@/components/shared/error-state";
import { PageSkeleton } from "@/components/shared/page-skeleton";
import { StatusBadge } from "@/components/shared/status-badge";
import { ApiError } from "@/lib/api-client";
import { datasetLabel, paramsLabel } from "@/lib/format";
import { hasMetrics, useRun } from "../hooks/use-runs";
import { ByTypeChart } from "./by-type-chart";
import { ChunkStatsCard } from "./chunk-stats-card";
import { DeleteRunButton } from "./delete-run-button";
import { MetricCards } from "./metric-cards";
import { QuestionResults } from "./question-results";
import { RunConfigCard } from "./run-config-card";
import { RunHealthCard } from "./run-health-card";

export function RunDetailView() {
  const { id } = useParams<{ id: string }>();
  const runId = Number(id);
  const router = useRouter();
  const { data: run, error, isLoading } = useRun(runId);

  if (isLoading) return <PageSkeleton />;
  if (error || !run) {
    return (
      <Container className="pt-6">
        <ErrorState error={error ?? "Not found"} title={error instanceof ApiError && error.status === 404 ? `Run #${id} not found` : "Could not load run"} />
      </Container>
    );
  }

  const params = paramsLabel(run.strategy_params);
  return (
    <Container className="pb-12">
      <Stack gap="lg">
        <PageHeader
          crumbs={[{ label: "Runs", href: "/runs" }, { label: `#${run.id}` }]}
          title={
            <span className="flex flex-wrap items-center gap-3">
              Run #{run.id}: {run.strategy} on {datasetLabel(run.dataset)}
              <StatusBadge status={run.status} progress={run.progress} />
            </span>
          }
          description={
            <span className="font-mono text-xs">
              {params || "default params"} · {run.retriever} · k={run.k} · {run.max_questions ?? "all"} questions · seed {run.seed}
              {run.label && ` · “${run.label}”`}
            </span>
          }
          actions={
            <>
              <Button variant="outline" nativeButton={false} render={<Link href={`/runs/new?from=${run.id}`} />}>
                <RotateCcw /> Re-run with changes
              </Button>
              <DeleteRunButton runId={run.id} withLabel onDeleted={() => router.push("/runs")} />
            </>
          }
        />

        {(run.status === "pending" || run.status === "running") && (
          <Card>
            <CardContent className="flex flex-col gap-3">
              <div className="text-sm font-medium">
                {run.status === "pending" ? "Waiting to start…" : "Chunking, indexing and scoring…"}
              </div>
              <Progress value={Math.round(run.progress * 100)} />
              <p className="text-xs text-muted-foreground">This page updates by itself. Big datasets with dense retrieval take a few minutes.</p>
            </CardContent>
          </Card>
        )}

        {run.status === "failed" && (
          <Alert variant="destructive">
            <CircleX />
            <AlertTitle>The run failed</AlertTitle>
            <AlertDescription className="font-mono text-xs whitespace-pre-wrap">{run.error}</AlertDescription>
          </Alert>
        )}

        {hasMetrics(run) && (
          <>
            <MetricCards metrics={run.metrics} />
            <div className="grid gap-6 xl:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
              <RunHealthCard run={run} />
              <ByTypeChart metrics={run.metrics} />
            </div>
            <div className="grid gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
              <ChunkStatsCard run={run} />
              <RunConfigCard run={run} />
            </div>
            <QuestionResults runId={run.id} metrics={run.metrics} />
          </>
        )}
        {!hasMetrics(run) && <RunConfigCard run={run} />}
      </Stack>
    </Container>
  );
}
