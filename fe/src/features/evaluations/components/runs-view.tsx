"use client";

import Link from "next/link";
import { ChevronLeft, ChevronRight, FlaskConical } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Empty, EmptyContent, EmptyDescription, EmptyHeader, EmptyTitle } from "@/components/ui/empty";
import { Skeleton } from "@/components/ui/skeleton";
import { Stack } from "@/components/layout/stack";
import { ErrorState } from "@/components/shared/error-state";
import { FilterBar, FilterField } from "@/components/shared/filter-bar";
import { OptionSelect } from "@/components/shared/option-select";
import { useRunsView } from "../hooks/use-runs-view";
import { CompareTray } from "./compare-tray";
import { RunsTable } from "./runs-table";

export function RunsView() {
  const v = useRunsView();
  const items = v.runs.data?.items ?? [];
  return (
    <Stack gap="md">
      <FilterBar>
        <FilterField label="Dataset">
          <OptionSelect aria-label="Dataset" className="min-w-56" value={v.filters.dataset} onChange={v.filters.setDataset} options={v.options.datasets} />
        </FilterField>
        <FilterField label="Strategy">
          <OptionSelect aria-label="Strategy" value={v.filters.strategy} onChange={v.filters.setStrategy} options={v.options.strategies} />
        </FilterField>
        <FilterField label="Status">
          <OptionSelect aria-label="Status" value={v.filters.status} onChange={v.filters.setStatus} options={v.options.statuses} />
        </FilterField>
        <p className="ml-auto text-sm text-muted-foreground">Tick two runs on the same dataset to compare them.</p>
      </FilterBar>

      {v.runs.error ? (
        <ErrorState error={v.runs.error} title="Could not load runs" />
      ) : v.runs.isLoading ? (
        <Skeleton className="h-96 w-full" />
      ) : items.length === 0 ? (
        <Empty className="border">
          <EmptyHeader>
            <EmptyTitle>No runs match</EmptyTitle>
            <EmptyDescription>Start one from the form, or from the CLI: make eval D=large/02_recursive S=fixed_size</EmptyDescription>
          </EmptyHeader>
          <EmptyContent>
            <Button nativeButton={false} render={<Link href="/runs/new" />}>
              <FlaskConical /> New run
            </Button>
          </EmptyContent>
        </Empty>
      ) : (
        <RunsTable runs={items} />
      )}

      {v.pageCount > 1 && (
        <div className="flex items-center justify-end gap-2 text-sm text-muted-foreground">
          <span className="tabular">
            Page {v.page + 1} of {v.pageCount} · {v.total} runs
          </span>
          <Button variant="outline" size="icon-sm" disabled={v.page === 0} onClick={() => v.setPage(v.page - 1)} aria-label="Previous page">
            <ChevronLeft />
          </Button>
          <Button variant="outline" size="icon-sm" disabled={v.page + 1 >= v.pageCount} onClick={() => v.setPage(v.page + 1)} aria-label="Next page">
            <ChevronRight />
          </Button>
        </div>
      )}
      <CompareTray />
    </Stack>
  );
}
