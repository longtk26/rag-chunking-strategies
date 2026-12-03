"use client";

import Link from "next/link";
import { ExternalLink, FlaskConical } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { ErrorState } from "@/components/shared/error-state";
import { HelpHint } from "@/components/shared/help-hint";
import { useStrategyMap } from "@/features/strategies/hooks/use-strategies";
import { int } from "@/lib/format";
import { QUESTION_TYPES } from "@/lib/metrics";
import { useDatasets } from "../hooks/use-datasets";

export function DatasetsTable() {
  const datasets = useDatasets();
  const strategies = useStrategyMap();
  if (datasets.error) return <ErrorState error={datasets.error} />;
  if (datasets.isLoading) return <Skeleton className="h-96" />;
  const rows = [...(datasets.data ?? [])].sort((a, b) => a.tier.localeCompare(b.tier) || a.name.localeCompare(b.name));

  return (
    <div className="overflow-x-auto rounded-lg border">
      <Table className="tabular">
        <TableHeader>
          <TableRow>
            <TableHead>Dataset</TableHead>
            <TableHead>Built for</TableHead>
            <TableHead>
              <span className="inline-flex items-center gap-1">
                Scope
                <HelpHint>
                  corpus: each question searches every document. document: only its own document (a long one), so watch k against chunks per doc.
                </HelpHint>
              </span>
            </TableHead>
            <TableHead className="text-right">Docs</TableHead>
            <TableHead className="text-right">Chars</TableHead>
            <TableHead className="text-right">Questions</TableHead>
            <TableHead>Question types</TableHead>
            <TableHead>Source</TableHead>
            <TableHead />
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map((d) => {
            // the strategy whose target_dataset is this dataset (dataset.strategy is a free-text family name)
            const s = [...strategies.map.values()].find((x) => x.target_dataset === d.name);
            return (
              <TableRow key={d.key}>
                <TableCell className="whitespace-nowrap">
                  <div className="font-medium">{d.name}</div>
                  <div className="text-xs text-muted-foreground">{d.tier}</div>
                </TableCell>
                <TableCell className="max-w-44">
                  {s?.title ?? d.strategy}
                  {s && !s.implemented && <div className="text-xs text-muted-foreground">to build</div>}
                </TableCell>
                <TableCell>
                  <Badge variant={d.scope === "document" ? "secondary" : "outline"}>{d.scope}</Badge>
                </TableCell>
                <TableCell className="text-right">{int(d.docs)}</TableCell>
                <TableCell className="text-right">{d.chars >= 1e6 ? `${(d.chars / 1e6).toFixed(1)} M` : `${Math.round(d.chars / 1000)} k`}</TableCell>
                <TableCell className="text-right">{int(d.questions)}</TableCell>
                <TableCell>
                  <div className="flex max-w-72 flex-wrap gap-1">
                    {Object.entries(d.question_types).map(([t, n]) => (
                      <Tooltip key={t}>
                        <TooltipTrigger render={<span />}>
                          <Badge variant="outline" className="font-normal">
                            {t} <span className="text-muted-foreground">{n}</span>
                          </Badge>
                        </TooltipTrigger>
                        <TooltipContent>{QUESTION_TYPES[t] ?? t}</TooltipContent>
                      </Tooltip>
                    ))}
                  </div>
                </TableCell>
                <TableCell className="min-w-64 max-w-80">
                  <div className="flex items-center gap-1 text-sm">
                    {d.url ? (
                      <a href={d.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-primary hover:underline">
                        {d.source} <ExternalLink className="size-3" />
                      </a>
                    ) : (
                      d.source
                    )}
                  </div>
                  {d.notes && <p className="line-clamp-2 text-xs text-pretty text-muted-foreground" title={d.notes}>{d.notes}</p>}
                  {d.license && <p className="text-xs text-muted-foreground">{d.license}</p>}
                </TableCell>
                <TableCell>
                  <Button
                    variant="ghost"
                    size="icon-sm"
                    nativeButton={false}
                    render={<Link href={`/runs/new?dataset=${encodeURIComponent(d.key)}&strategy=${s?.implemented ? s.name : "fixed_size"}`} />}
                    aria-label={`New run on ${d.key}`}
                  >
                    <FlaskConical />
                  </Button>
                </TableCell>
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
    </div>
  );
}
