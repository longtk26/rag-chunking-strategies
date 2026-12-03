import type { ReactNode } from "react";
import Link from "next/link";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { duration } from "@/lib/format";
import type { TEvalRun } from "@/types/api";

export function RunConfigCard({ run }: { run: TEvalRun }) {
  const rows: [string, ReactNode][] = [
    ["Dataset", <Link key="d" href="/datasets" className="text-primary underline-offset-4 hover:underline">{run.dataset}</Link>],
    ["Scope", "scope" in run.metrics ? run.metrics.scope : "–"],
    ["Strategy", run.strategy],
    ["Retriever", `${run.retriever}, k = ${run.k}`],
    ["Questions", `${run.max_questions ?? "all"} (seed ${run.seed})`],
    ["Took", duration(run.created_at, run.finished_at) || "–"],
  ];
  return (
    <Card>
      <CardHeader>
        <CardTitle>Configuration</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-sm">
          {rows.map(([k, v]) => (
            <div key={k} className="contents">
              <dt className="text-muted-foreground">{k}</dt>
              <dd className="min-w-0 truncate">{v}</dd>
            </div>
          ))}
        </dl>
        {Object.keys(run.strategy_params).length > 0 && (
          <div>
            <div className="mb-1.5 text-xs font-medium text-muted-foreground">Strategy params</div>
            <pre className="overflow-x-auto rounded-md bg-muted p-3 font-mono text-xs leading-relaxed">
              {JSON.stringify(run.strategy_params, null, 2)}
            </pre>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
