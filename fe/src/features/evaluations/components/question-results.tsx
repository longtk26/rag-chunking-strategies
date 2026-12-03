"use client";

import Link from "next/link";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { CiBar } from "@/components/shared/ci-bar";
import { ErrorState } from "@/components/shared/error-state";
import { FilterBar, FilterField } from "@/components/shared/filter-bar";
import { OptionSelect } from "@/components/shared/option-select";
import { fmt3, int } from "@/lib/format";
import { seg } from "@/lib/api-client";
import type { TRunMetrics } from "@/types/api";
import { useQuestionResults } from "../hooks/use-question-results";
import { OutcomeBadge } from "./outcome-badge";

const OUTCOME_OPTIONS = [
  { value: "all", label: "Any outcome" },
  { value: "miss", label: "Miss", hint: "no item ≥ 50%" },
  { value: "partial", label: "Partial", hint: "hit, not complete" },
  { value: "hit", label: "Hit", hint: "some item ≥ 50%" },
  { value: "complete", label: "Complete", hint: "all items ≥ 90%" },
  { value: "unanswerable", label: "Unanswerable" },
];
const SORT_OPTIONS = [
  { value: "recall_asc", label: "Worst recall first" },
  { value: "recall_desc", label: "Best recall first" },
  { value: "rank_asc", label: "Best rank first" },
  { value: "id", label: "Question id" },
];

type QuestionResultsProps = { runId: number; metrics: TRunMetrics };

export function QuestionResults({ runId, metrics }: QuestionResultsProps) {
  const q = useQuestionResults(runId, true);
  const types = Object.keys(metrics.by_type);
  const items = q.query.data?.items ?? [];

  return (
    <Card>
      <CardHeader>
        <CardTitle>Questions</CardTitle>
        <CardDescription>
          Numbers say how much; questions say why. Open the worst ones and name the failure: evidence cut in half, right section
          but wrong chunk, chunk lacks the question&apos;s words, or vocabulary mismatch.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <FilterBar>
          <FilterField label="Type">
            <OptionSelect
              aria-label="Question type"
              value={q.type}
              onChange={q.setType}
              options={[{ value: "all", label: "All types" }, ...types.map((t) => ({ value: t, label: t, hint: String(metrics.by_type[t].n) }))]}
            />
          </FilterField>
          <FilterField label="Outcome">
            <OptionSelect aria-label="Outcome" className="min-w-44" value={q.outcome} onChange={q.setOutcome} options={OUTCOME_OPTIONS} />
          </FilterField>
          <FilterField label="Sort">
            <OptionSelect aria-label="Sort" className="min-w-44" value={q.sort} onChange={q.setSort} options={SORT_OPTIONS} />
          </FilterField>
          <span className="ml-auto text-sm text-muted-foreground tabular">{q.total} questions</span>
        </FilterBar>

        {q.query.error ? (
          <ErrorState error={q.query.error} />
        ) : q.query.isLoading ? (
          <Skeleton className="h-96" />
        ) : (
          <div className="overflow-x-auto rounded-lg border">
            <Table className="tabular">
              <TableHeader>
                <TableRow>
                  <TableHead>Question</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead>Outcome</TableHead>
                  <TableHead className="min-w-40">Recall</TableHead>
                  <TableHead className="text-right">First match</TableHead>
                  <TableHead className="text-right">Evidence</TableHead>
                  <TableHead className="text-right">Chars read</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {items.map((r) => (
                  <TableRow key={r.question_id} className="group">
                    <TableCell className="max-w-xl">
                      <Link
                        href={`/runs/${runId}/questions/${seg(r.question_id)}${q.search ? `?${q.search}` : ""}`}
                        className="line-clamp-2 font-medium text-pretty underline-offset-4 group-hover:text-primary hover:underline"
                      >
                        {r.question}
                      </Link>
                      <span className="font-mono text-xs text-muted-foreground">{r.question_id}</span>
                    </TableCell>
                    <TableCell>
                      <Badge variant="secondary">{r.type}</Badge>
                    </TableCell>
                    <TableCell>
                      <OutcomeBadge result={r} />
                    </TableCell>
                    <TableCell>
                      {r.recall === null ? (
                        <span className="text-muted-foreground">–</span>
                      ) : (
                        <div className="flex items-center gap-2">
                          <span className="w-10">{fmt3(r.recall)}</span>
                          <CiBar value={r.recall} className="w-20" />
                        </div>
                      )}
                    </TableCell>
                    <TableCell className="text-right">
                      {r.reciprocal_rank ? `#${Math.round(1 / r.reciprocal_rank)}` : <span className="text-muted-foreground">none</span>}
                    </TableCell>
                    <TableCell className="text-right">{r.evidence.length}</TableCell>
                    <TableCell className="text-right">{int(r.retrieved_chars)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}

        {q.pageCount > 1 && (
          <div className="flex items-center justify-end gap-2 text-sm text-muted-foreground">
            <span className="tabular">
              Page {q.page + 1} of {q.pageCount}
            </span>
            <Button variant="outline" size="icon-sm" disabled={q.page === 0} onClick={() => q.setPage(q.page - 1)} aria-label="Previous page">
              <ChevronLeft />
            </Button>
            <Button variant="outline" size="icon-sm" disabled={q.page + 1 >= q.pageCount} onClick={() => q.setPage(q.page + 1)} aria-label="Next page">
              <ChevronRight />
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
