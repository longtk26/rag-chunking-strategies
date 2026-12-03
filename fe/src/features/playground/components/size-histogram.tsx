"use client";

import { Bar, BarChart, CartesianGrid, XAxis, YAxis } from "recharts";
import { ChartContainer, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart";
import type { TChunk } from "@/types/api";
import { sizeHistogram } from "../lib/boundaries";

const config = { chunks: { label: "Chunks", color: "var(--series-1)" } } satisfies ChartConfig;

/** How chunk lengths are distributed: a tight spike = fixed-size behaviour, a spread = structure-aware cuts. */
export function SizeHistogram({ chunks }: { chunks: TChunk[] }) {
  const data = sizeHistogram(chunks);
  return (
    <ChartContainer config={config} className="aspect-auto h-64 w-full">
      <BarChart data={data} margin={{ top: 8, right: 8, left: -16, bottom: 8 }} barCategoryGap={2}>
        <CartesianGrid vertical={false} />
        <XAxis dataKey="from" tickLine={false} axisLine={false} label={{ value: "chunk length (chars)", position: "insideBottom", offset: -4, fontSize: 11 }} />
        <YAxis allowDecimals={false} tickLine={false} axisLine={false} />
        <ChartTooltip cursor={{ fill: "var(--muted)", opacity: 0.6 }} content={<ChartTooltipContent labelFormatter={(_, p) => `${p?.[0]?.payload?.range} chars`} />} />
        <Bar dataKey="chunks" fill="var(--color-chunks)" radius={[4, 4, 0, 0]} />
      </BarChart>
    </ChartContainer>
  );
}
