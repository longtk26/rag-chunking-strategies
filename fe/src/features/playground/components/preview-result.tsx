"use client";

import { useState } from "react";
import { CircleAlert, CircleCheck } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { HelpHint } from "@/components/shared/help-hint";
import { int, pct } from "@/lib/format";
import type { TPreviewResponse } from "@/types/api";
import { BoundaryView } from "./boundary-view";
import { ChunkList } from "./chunk-list";
import { SizeHistogram } from "./size-histogram";

export function PreviewResult({ result }: { result: TPreviewResponse }) {
  const [active, setActive] = useState<number | null>(null);
  const s = result.stats;
  const stats: [string, string][] = [
    ["Chunks", int(s.count)],
    ["Mean chars", int(s.mean_chars)],
    ["Min / max", `${int(s.min_chars)} / ${int(s.max_chars)}`],
    ["Coverage", pct(s.coverage, 1)],
    ["Time", `${result.elapsed_ms.toFixed(0)} ms`],
  ];
  return (
    <div className="flex flex-col gap-4">
      {result.problems.length > 0 ? (
        <Alert variant="destructive">
          <CircleAlert />
          <AlertTitle>The chunks break the contract ({result.problems.length})</AlertTitle>
          <AlertDescription>
            <ul className="list-disc pl-4 font-mono text-xs">
              {result.problems.map((p) => (
                <li key={p}>{p}</li>
              ))}
            </ul>
            <span className="mt-1 block">An evaluation run with these chunks would fail. See “The contract” in docs/chunking-guide.md.</span>
          </AlertDescription>
        </Alert>
      ) : (
        <Alert>
          <CircleCheck className="text-good-foreground" />
          <AlertTitle>Contract OK</AlertTitle>
          <AlertDescription>Order, bounds, spans and coverage pass the same checks the evaluator runs.</AlertDescription>
        </Alert>
      )}

      <div className="grid grid-cols-2 gap-px overflow-hidden rounded-xl border bg-border sm:grid-cols-5">
        {stats.map(([label, value]) => (
          <div key={label} className="bg-card p-3">
            <div className="flex items-center gap-1 text-xs text-muted-foreground">
              {label}
              {label === "Coverage" && <HelpHint>Share of the document&apos;s non-space characters inside some chunk span. Below 95% fails the contract.</HelpHint>}
            </div>
            <div className="text-lg font-semibold tabular">{value}</div>
          </div>
        ))}
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="truncate text-base">
            {result.title || result.doc_id} <span className="font-mono text-xs font-normal text-muted-foreground">{result.text.length.toLocaleString("en-US")} chars</span>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <Tabs defaultValue="boundaries">
            <TabsList>
              <TabsTrigger value="boundaries">Boundaries</TabsTrigger>
              <TabsTrigger value="chunks">Chunks</TabsTrigger>
              <TabsTrigger value="sizes">Sizes</TabsTrigger>
            </TabsList>
            <TabsContent value="boundaries" className="mt-3">
              <div className="mb-3 flex flex-wrap gap-4 text-xs text-muted-foreground">
                <span className="flex items-center gap-1.5"><span className="h-3 w-5 rounded-sm bg-chunk-a/15" /><span className="h-3 w-5 rounded-sm bg-chunk-b/20" /> alternating chunks</span>
                <span className="flex items-center gap-1.5"><span className="h-3 w-5 rounded-sm bg-chunk-a/35" /> overlap (in two chunks)</span>
                <span className="flex items-center gap-1.5"><span className="line-through">text</span> in no chunk</span>
                <span className="flex items-center gap-1.5"><span className="rounded bg-foreground px-1 text-[10px] font-semibold text-background">3</span> chunk start</span>
              </div>
              <div className="max-h-[70vh] overflow-y-auto rounded-lg border bg-muted/30 p-4">
                <BoundaryView text={result.text} chunks={result.chunks} activeChunk={active} onHover={setActive} />
              </div>
            </TabsContent>
            <TabsContent value="chunks" className="mt-3 max-h-[70vh] overflow-y-auto">
              <ChunkList text={result.text} chunks={result.chunks} activeChunk={active} onHover={setActive} />
            </TabsContent>
            <TabsContent value="sizes" className="mt-3">
              <SizeHistogram chunks={result.chunks} />
            </TabsContent>
          </Tabs>
        </CardContent>
      </Card>
    </div>
  );
}
