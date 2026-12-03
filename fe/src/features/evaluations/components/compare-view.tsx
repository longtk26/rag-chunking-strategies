"use client";

import Link from "next/link";
import { ArrowLeftRight, TriangleAlert } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from "@/components/ui/empty";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Stack } from "@/components/layout/stack";
import { ErrorState } from "@/components/shared/error-state";
import { FilterField } from "@/components/shared/filter-bar";
import { OptionSelect } from "@/components/shared/option-select";
import { Segmented } from "@/components/shared/segmented";
import { seg } from "@/lib/api-client";
import { fmt3, int, paramsLabel, signed } from "@/lib/format";
import { cn } from "@/lib/utils";
import { useCompareView, verdictOf } from "../hooks/use-compare-view";
import { ForestPlot, VerdictLabel } from "./forest-plot";

const MAX_ROWS = 100;

export function CompareView() {
  const v = useCompareView();
  const d = v.derived;
  const recall = v.compare.data?.metrics.recall;

  return (
    <Stack gap="lg">
      <Card>
        <CardContent className="flex flex-wrap items-end gap-4">
          <FilterField label="Run A (reference)">
            <OptionSelect aria-label="Run A" className="min-w-72" value={v.a ? String(v.a) : undefined} onChange={(id) => v.setRun("a", id)} options={v.optionsA} placeholder="Pick a run" />
          </FilterField>
          <Button variant="outline" size="icon" onClick={v.swap} disabled={!v.a || !v.b} aria-label="Swap A and B">
            <ArrowLeftRight />
          </Button>
          <FilterField label="Run B (candidate), same dataset">
            <OptionSelect aria-label="Run B" className="min-w-72" value={v.b ? String(v.b) : undefined} onChange={(id) => v.setRun("b", id)} options={v.optionsB} placeholder="Pick a run" />
          </FilterField>
        </CardContent>
      </Card>

      {!v.a || !v.b ? (
        <Empty className="border">
          <EmptyHeader>
            <EmptyTitle>Pick two runs</EmptyTitle>
            <EmptyDescription>
              Both should use the same dataset, seed, question count, retriever and k, so they answer the same questions. Tip: tick two runs in the Runs table.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : v.compare.error ? (
        <ErrorState error={v.compare.error} title="Could not compare these runs" />
      ) : v.compare.isLoading || !d || !recall ? (
        <Skeleton className="h-96" />
      ) : (
        <>
          {!d.comparable && (
            <Alert>
              <TriangleAlert />
              <AlertTitle>Different setups</AlertTitle>
              <AlertDescription>
                The runs differ in retriever, k, seed or question count. Only the {v.compare.data!.common_questions} questions both answered are compared, and
                part of the difference may come from the setup, not the chunking.
              </AlertDescription>
            </Alert>
          )}

          <Card>
            <CardHeader>
              <CardTitle className="flex flex-wrap items-center gap-2 text-lg">
                <VerdictLabel verdict={verdictOf(recall.ci)} className="text-lg" />
                <span className="font-normal text-muted-foreground">on recall:</span>
                <span className="tabular">
                  {signed(recall.mean_diff)} [{signed(recall.ci[0])}, {signed(recall.ci[1])}]
                </span>
              </CardTitle>
              <CardDescription>
                Paired bootstrap over {recall.n} common questions. B counts as better only when the whole 95% interval of B − A sits above 0.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <ForestPlot metrics={v.compare.data!.metrics} />
            </CardContent>
          </Card>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>What changed</CardTitle>
                <CardDescription>Change one thing at a time, so the difference has one cause.</CardDescription>
              </CardHeader>
              <CardContent>
                <Table className="tabular">
                  <TableHeader>
                    <TableRow>
                      <TableHead>Setting</TableHead>
                      <TableHead>
                        A <Link className="text-primary hover:underline" href={`/runs/${d.ra.id}`}>#{d.ra.id}</Link>
                      </TableHead>
                      <TableHead>
                        B <Link className="text-primary hover:underline" href={`/runs/${d.rb.id}`}>#{d.rb.id}</Link>
                      </TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {d.diff.length === 0 ? (
                      <TableRow>
                        <TableCell colSpan={3} className="text-muted-foreground">
                          Identical settings: the difference should be 0 (a determinism check).
                        </TableCell>
                      </TableRow>
                    ) : (
                      d.diff.map((r) => (
                        <TableRow key={r.key}>
                          <TableCell className="font-medium">{r.key}</TableCell>
                          <TableCell className="font-mono text-xs">{r.a}</TableCell>
                          <TableCell className="font-mono text-xs">{r.b}</TableCell>
                        </TableRow>
                      ))
                    )}
                  </TableBody>
                </Table>
                <p className="mt-3 font-mono text-xs text-muted-foreground">
                  A: {d.ra.strategy} {paramsLabel(d.ra.strategy_params)}
                  <br />
                  B: {d.rb.strategy} {paramsLabel(d.rb.strategy_params)}
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Is it fair?</CardTitle>
                <CardDescription>Recall rises with chunk size and with characters read. Check both before crediting the strategy.</CardDescription>
              </CardHeader>
              <CardContent className="flex flex-col gap-4 text-sm">
                <FairRow label="Mean chunk chars" a={d.sizes[0]} b={d.sizes[1]} />
                <FairRow
                  label="Chars read per question"
                  a={"overall" in d.ra.metrics ? d.ra.metrics.overall.retrieved_chars : 0}
                  b={"overall" in d.rb.metrics ? d.rb.metrics.overall.retrieved_chars : 0}
                />
                {Math.abs(d.budget - 1) > 0.25 && (
                  <Alert>
                    <TriangleAlert />
                    <AlertDescription>
                      B reads {d.budget.toFixed(1)}× the characters of A. Part of any recall gain is “read more”. Compare at a similar budget: change k (e.g. B at k=
                      {Math.max(1, Math.round(d.ra.k / d.budget))}) or the chunk size.
                    </AlertDescription>
                  </Alert>
                )}
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Per question</CardTitle>
              <CardDescription>Largest recall changes first. Open both runs on the same question to see what the strategy did differently.</CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col gap-4">
              <Segmented
                aria-label="Filter questions"
                value={v.filter}
                onChange={v.setFilter}
                options={[
                  { value: "all", label: `All (${d.totalQuestions})` },
                  { value: "b-wins", label: `B wins (${recall.wins})` },
                  { value: "a-wins", label: `A wins (${recall.losses})` },
                  { value: "ties", label: `Ties (${recall.ties})` },
                ]}
              />
              <div className="overflow-x-auto rounded-lg border">
                <Table className="tabular">
                  <TableHeader>
                    <TableRow>
                      <TableHead>Question</TableHead>
                      <TableHead>Type</TableHead>
                      <TableHead className="text-right">Recall A</TableHead>
                      <TableHead className="text-right">Recall B</TableHead>
                      <TableHead className="text-right">B − A</TableHead>
                      <TableHead>Open</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {d.questions.slice(0, MAX_ROWS).map((q) => (
                      <TableRow key={q.question_id}>
                        <TableCell className="max-w-xl">
                          <span className="line-clamp-2">{q.question}</span>
                        </TableCell>
                        <TableCell>
                          <Badge variant="secondary">{q.type}</Badge>
                        </TableCell>
                        <TableCell className="text-right">{fmt3(q.recall[0])}</TableCell>
                        <TableCell className="text-right">{fmt3(q.recall[1])}</TableCell>
                        <TableCell className={cn("text-right font-semibold", q.diff > 0 ? "text-good-foreground" : q.diff < 0 ? "text-critical-foreground" : "text-muted-foreground")}>
                          {signed(q.diff)}
                        </TableCell>
                        <TableCell className="whitespace-nowrap">
                          <Link className="text-primary hover:underline" href={`/runs/${d.ra.id}/questions/${seg(q.question_id)}`}>
                            in A
                          </Link>
                          {" · "}
                          <Link className="text-primary hover:underline" href={`/runs/${d.rb.id}/questions/${seg(q.question_id)}`}>
                            in B
                          </Link>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
              {d.questions.length > MAX_ROWS && (
                <p className="text-xs text-muted-foreground">Showing the {MAX_ROWS} largest changes of {d.questions.length}.</p>
              )}
            </CardContent>
          </Card>
        </>
      )}
    </Stack>
  );
}

function FairRow({ label, a, b }: { label: string; a: number; b: number }) {
  const ratio = a ? b / a : 1;
  const off = Math.abs(ratio - 1) > 0.25;
  return (
    <div className="grid grid-cols-[1fr_auto_auto_auto] items-baseline gap-4">
      <span className="text-muted-foreground">{label}</span>
      <span className="tabular">A {int(a)}</span>
      <span className="tabular">B {int(b)}</span>
      <span className={cn("w-16 text-right font-semibold tabular", off ? "text-warning-foreground" : "text-good-foreground")}>{ratio.toFixed(2)}×</span>
    </div>
  );
}
