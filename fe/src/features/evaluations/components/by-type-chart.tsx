"use client";

import { Bar, BarChart, CartesianGrid, LabelList, XAxis, YAxis } from "recharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ChartContainer, ChartLegend, ChartLegendContent, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { HelpHint } from "@/components/shared/help-hint";
import { fmt3, int } from "@/lib/format";
import { QUESTION_TYPES } from "@/lib/metrics";
import type { TRunMetrics } from "@/types/api";

const config = {
  recall: { label: "Recall", color: "var(--series-1)" },
  complete: { label: "Complete", color: "var(--series-2)" },
} satisfies ChartConfig;

export function ByTypeChart({ metrics }: { metrics: TRunMetrics }) {
  const rows = Object.entries(metrics.by_type)
    .map(([type, b]) => ({ type, ...b }))
    .sort((a, b) => b.n - a.n);
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-1.5">
          By question type
          <HelpHint>
            {Object.entries(QUESTION_TYPES).map(([t, d]) => (
              <span key={t} className="block">
                <b>{t}</b>: {d}
              </span>
            ))}
          </HelpHint>
        </CardTitle>
        <CardDescription>“boundary” should improve with overlap or structure-aware cuts; “multi” needs Complete.</CardDescription>
      </CardHeader>
      <CardContent>
        <Tabs defaultValue="chart">
          <TabsList>
            <TabsTrigger value="chart">Chart</TabsTrigger>
            <TabsTrigger value="table">Table</TabsTrigger>
          </TabsList>
          <TabsContent value="chart">
            <ChartContainer config={config} className="aspect-auto h-64 w-full">
              <BarChart data={rows} margin={{ top: 20, right: 8, left: -12 }} barGap={2} barCategoryGap="28%">
                <CartesianGrid vertical={false} />
                <XAxis dataKey="type" tickLine={false} axisLine={false} tickFormatter={(t: string) => `${t} (${rows.find((r) => r.type === t)?.n})`} />
                <YAxis domain={[0, 1]} ticks={[0, 0.25, 0.5, 0.75, 1]} tickLine={false} axisLine={false} />
                <ChartTooltip cursor={{ fill: "var(--muted)", opacity: 0.6 }} content={<ChartTooltipContent />} />
                <ChartLegend content={<ChartLegendContent />} />
                {(["recall", "complete"] as const).map((key) => (
                  <Bar key={key} dataKey={key} fill={`var(--color-${key})`} radius={[4, 4, 0, 0]} maxBarSize={44}>
                    <LabelList dataKey={key} position="top" className="fill-foreground" fontSize={11} formatter={(v: unknown) => fmt3(Number(v))} />
                  </Bar>
                ))}
              </BarChart>
            </ChartContainer>
          </TabsContent>
          <TabsContent value="table">
            <Table className="tabular">
              <TableHeader>
                <TableRow>
                  <TableHead>Type</TableHead>
                  <TableHead className="text-right">Questions</TableHead>
                  <TableHead className="text-right">Recall</TableHead>
                  <TableHead className="text-right">Complete</TableHead>
                  <TableHead className="text-right">Hit</TableHead>
                  <TableHead className="text-right">MRR</TableHead>
                  <TableHead className="text-right">Precision</TableHead>
                  <TableHead className="text-right">Chars read</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {rows.map((r) => (
                  <TableRow key={r.type}>
                    <TableCell className="font-medium">{r.type}</TableCell>
                    <TableCell className="text-right">{r.n}</TableCell>
                    <TableCell className="text-right">{fmt3(r.recall)}</TableCell>
                    <TableCell className="text-right">{fmt3(r.complete)}</TableCell>
                    <TableCell className="text-right">{fmt3(r.hit)}</TableCell>
                    <TableCell className="text-right">{fmt3(r.mrr)}</TableCell>
                    <TableCell className="text-right">{fmt3(r.precision)}</TableCell>
                    <TableCell className="text-right">{int(r.retrieved_chars)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TabsContent>
        </Tabs>
      </CardContent>
    </Card>
  );
}
