"use client";

import Link from "next/link";
import { ChevronLeft, ChevronRight, Lightbulb } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Container } from "@/components/layout/container";
import { PageHeader } from "@/components/layout/page-header";
import { Stack } from "@/components/layout/stack";
import { ErrorState } from "@/components/shared/error-state";
import { MetricHelp } from "@/components/shared/metric-help";
import { PageSkeleton } from "@/components/shared/page-skeleton";
import { fmt3, int, pct } from "@/lib/format";
import { cn } from "@/lib/utils";
import { useQuestionView } from "../hooks/use-question-view";
import { DocumentHighlighter } from "./document-highlighter";
import { OutcomeBadge } from "./outcome-badge";

export function QuestionDetailView() {
  const v = useQuestionView();
  if (v.detail.isLoading) return <PageSkeleton />;
  if (v.detail.error || !v.detail.data || !v.derived) {
    return (
      <Container className="pt-6">
        <ErrorState error={v.detail.error ?? "Not found"} title="Could not load this question" />
      </Container>
    );
  }
  const { run, result: r } = v.detail.data;
  const { documents, retrieved, coverage, diagnosis } = v.derived;
  const doc = documents.find((d) => d.id === v.activeDoc) ?? documents[0];

  return (
    <Container className="pb-12">
      <Stack gap="lg">
        <PageHeader
          crumbs={[{ label: "Runs", href: "/runs" }, { label: `#${run.id}`, href: v.backHref }, { label: r.question_id }]}
          title={r.question}
          description={
            <span className="flex flex-wrap items-center gap-2">
              <Badge variant="secondary">{r.type}</Badge>
              <OutcomeBadge result={r} />
              <span className="line-clamp-3 basis-full" title={r.answer}>
                Answer: <span className="text-foreground">{r.answer || "–"}</span>
              </span>
            </span>
          }
          actions={
            <div className="flex items-center gap-2">
              {v.position && <span className="text-sm text-muted-foreground tabular">{v.position}</span>}
              <Button variant="outline" size="icon" disabled={!v.prevHref} nativeButton={false} render={<Link href={v.prevHref ?? "#"} />} aria-label="Previous question">
                <ChevronLeft />
              </Button>
              <Button variant="outline" size="icon" disabled={!v.nextHref} nativeButton={false} render={<Link href={v.nextHref ?? "#"} />} aria-label="Next question">
                <ChevronRight />
              </Button>
            </div>
          }
        />

        <div className="grid grid-cols-2 gap-px overflow-hidden rounded-xl border bg-border sm:grid-cols-5">
          {(
            [
              ["Recall", fmt3(r.recall), "recall"],
              ["Precision", fmt3(r.precision), "precision"],
              ["IoU", fmt3(r.iou), "iou"],
              ["First match", r.reciprocal_rank ? `#${Math.round(1 / r.reciprocal_rank)}` : "none", "mrr"],
              ["Chars read", int(r.retrieved_chars), null],
            ] as const
          ).map(([label, value, metric]) => (
            <div key={label} className="bg-card p-3">
              <div className="flex items-center gap-1 text-xs text-muted-foreground">
                {label} {metric && <MetricHelp metric={metric} />}
              </div>
              <div className="text-xl font-semibold tabular">{value}</div>
            </div>
          ))}
        </div>

        <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,22rem)_minmax(0,1fr)]">
          <Stack gap="md" className="lg:sticky lg:top-4">
            {diagnosis && (
              <Card className="border-warning/60">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <Lightbulb className="size-4 text-warning-foreground" /> Likely failure: {diagnosis.title}
                  </CardTitle>
                  <CardDescription>{diagnosis.detail}</CardDescription>
                </CardHeader>
                <CardContent className="text-sm">
                  <span className="font-medium">Strategy fix: </span>
                  <span className="text-muted-foreground">{diagnosis.fix}</span>
                  <p className="mt-2 text-xs text-muted-foreground">A heuristic guess. Confirm it in the highlighted text.</p>
                </CardContent>
              </Card>
            )}

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Gold evidence</CardTitle>
                <CardDescription>{r.evidence.length === 0 ? "None: this question is unanswerable." : "Underlined in amber. Coverage = share retrieved."}</CardDescription>
              </CardHeader>
              {r.evidence.length > 0 && (
                <CardContent>
                  <ul className="flex flex-col gap-3">
                    {r.evidence.map((e, i) => (
                      <li key={`${e.doc}-${e.start}`} className="text-sm">
                        <div className="mb-1 flex items-center justify-between gap-2 text-xs">
                          <button type="button" className="truncate text-primary hover:underline" onClick={() => v.setDocTab(e.doc)}>
                            {documents.find((d) => d.id === e.doc)?.title || e.doc}
                          </button>
                          <span className={cn("shrink-0 font-semibold tabular", coverage[i] >= 0.9 ? "text-good-foreground" : coverage[i] >= 0.5 ? "text-warning-foreground" : "text-critical-foreground")}>
                            {pct(coverage[i])} covered
                          </span>
                        </div>
                        <p className="line-clamp-4 border-l-[3px] border-evidence pl-2 text-pretty text-muted-foreground">{e.text}</p>
                      </li>
                    ))}
                  </ul>
                </CardContent>
              )}
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Retrieved chunks (top {run.k})</CardTitle>
                <CardDescription>Blue background. Hover or click to find one in the text.</CardDescription>
              </CardHeader>
              <CardContent>
                <ol className="flex flex-col gap-1">
                  {retrieved.map((x) => (
                    <li key={x.rank}>
                      <button
                        type="button"
                        onMouseEnter={() => x.doc_id === doc.id && v.setActiveRank(x.rank)}
                        onMouseLeave={() => v.setActiveRank(null)}
                        onClick={() => v.focusChunk(x.doc_id, x.rank)}
                        className={cn(
                          "flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-sm hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none",
                          v.activeRank === x.rank && "bg-muted",
                        )}
                      >
                        <span className="rounded bg-retrieved px-1 text-[10px] leading-4 font-semibold text-on-seq-dark">#{x.rank}</span>
                        <span className="min-w-0 flex-1 truncate">
                          {documents.find((d) => d.id === x.doc_id)?.title || x.doc_id}
                          <span className="block font-mono text-[11px] text-muted-foreground">
                            {x.start}–{x.end} · score {x.score.toFixed(2)}
                          </span>
                        </span>
                        <span className={cn("shrink-0 text-xs tabular", x.evidenceChars > 0 ? "font-semibold text-good-foreground" : "text-muted-foreground")}>
                          {x.evidenceChars > 0 ? `${x.evidenceChars} ev. chars` : x.holdsEvidenceDoc ? "right doc" : "other doc"}
                        </span>
                      </button>
                    </li>
                  ))}
                </ol>
              </CardContent>
            </Card>
          </Stack>

          <Card className="min-w-0">
            <CardHeader className="gap-3">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <Tabs value={doc.id} onValueChange={(id) => v.setDocTab(String(id))} className="min-w-0">
                  <TabsList className="h-auto max-w-full flex-wrap justify-start">
                    {documents.map((d) => (
                      <TabsTrigger key={d.id} value={d.id} className="max-w-56">
                        <span className="truncate">{d.title || d.id}</span>
                        {r.evidence.some((e) => e.doc === d.id) && <span className="size-1.5 shrink-0 rounded-full bg-evidence" aria-label="holds evidence" />}
                      </TabsTrigger>
                    ))}
                  </TabsList>
                </Tabs>
                <div className="flex items-center gap-2">
                  <Switch id="excerpt" checked={v.excerpt} onCheckedChange={v.setExcerpt} />
                  <Label htmlFor="excerpt" className="text-sm font-normal">
                    Only around highlights
                  </Label>
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-4 text-xs text-muted-foreground">
                <span className="flex items-center gap-1.5">
                  <span className="inline-block h-3 w-6 rounded-sm bg-evidence/20 underline decoration-evidence decoration-[3px]" /> gold evidence
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="inline-block h-3 w-6 rounded-sm bg-retrieved/15" /> retrieved chunk
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="rounded bg-retrieved px-1 text-[10px] font-semibold text-on-seq-dark">#1</span> chunk start and rank
                </span>
                <span className="ml-auto font-mono">
                  {doc.id} · {doc.text.length.toLocaleString("en-US")} chars
                </span>
              </div>
            </CardHeader>
            <CardContent>
              <div className="max-h-[75vh] overflow-y-auto rounded-lg border bg-muted/30 p-4">
                <DocumentHighlighter result={r} doc={doc} excerpt={v.excerpt} activeRank={v.activeRank} />
              </div>
            </CardContent>
          </Card>
        </div>
      </Stack>
    </Container>
  );
}
