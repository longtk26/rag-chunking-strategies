"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { ErrorState } from "@/components/shared/error-state";
import { useRuns } from "../hooks/use-runs";
import { RunsTable } from "./runs-table";

export function RecentRuns() {
  const runs = useRuns({ limit: 6 });
  return (
    <Card>
      <CardHeader>
        <CardTitle>Recent runs</CardTitle>
        <CardDescription>Runs started here or with make eval / make sweep in be/.</CardDescription>
        <CardAction>
          <Button variant="outline" size="sm" nativeButton={false} render={<Link href="/runs" />}>
            All runs
          </Button>
        </CardAction>
      </CardHeader>
      <CardContent>
        {runs.error ? (
          <ErrorState error={runs.error} />
        ) : runs.isLoading ? (
          <Skeleton className="h-64" />
        ) : (
          <RunsTable runs={runs.data?.items ?? []} compact />
        )}
      </CardContent>
    </Card>
  );
}
