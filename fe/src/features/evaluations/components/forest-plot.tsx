import { CircleArrowDown, CircleArrowUp, CircleMinus } from "lucide-react";
import { MetricHelp } from "@/components/shared/metric-help";
import { fmt2, signed } from "@/lib/format";
import { METRICS } from "@/lib/metrics";
import { cn } from "@/lib/utils";
import type { TMetricName, TPairedMetric } from "@/types/api";
import { verdictOf, type TVerdict } from "../hooks/use-compare-view";

const VERDICT: Record<TVerdict, { label: string; icon: typeof CircleMinus; text: string; bar: string }> = {
  "b-better": { label: "B better", icon: CircleArrowUp, text: "text-good-foreground", bar: "bg-good" },
  "a-better": { label: "A better", icon: CircleArrowDown, text: "text-critical-foreground", bar: "bg-critical" },
  unclear: { label: "No clear difference", icon: CircleMinus, text: "text-muted-foreground", bar: "bg-muted-foreground/50" },
};

export function VerdictLabel({ verdict, className }: { verdict: TVerdict; className?: string }) {
  const v = VERDICT[verdict];
  return (
    <span className={cn("inline-flex items-center gap-1 font-medium", v.text, className)}>
      <v.icon className="size-4" /> {v.label}
    </span>
  );
}

const ORDER: TMetricName[] = ["recall", "complete", "mrr", "precision", "iou"];

/** Difference B − A per metric with its 95% paired-bootstrap interval, on one axis centred on 0. */
export function ForestPlot({ metrics }: { metrics: Record<string, TPairedMetric> }) {
  const rows = ORDER.filter((m) => metrics[m]);
  const extent = Math.max(0.02, ...rows.flatMap((m) => metrics[m].ci.map(Math.abs))) * 1.1;
  const x = (v: number) => `${50 + (v / extent) * 50}%`;
  return (
    <div className="flex flex-col">
      <div className="grid grid-cols-[7rem_minmax(0,1fr)_9rem_9rem] items-center gap-4 border-b pb-2 text-xs text-muted-foreground max-md:grid-cols-[6rem_minmax(0,1fr)_8rem]">
        <span>Metric</span>
        <div className="relative flex justify-between tabular">
          <span>{signed(-extent, 2)}</span>
          <span>A better ← 0 → B better</span>
          <span>{signed(extent, 2)}</span>
        </div>
        <span>B − A [95% CI]</span>
        <span className="max-md:hidden">B wins / losses / ties</span>
      </div>
      {rows.map((m) => {
        const p = metrics[m];
        const verdict = verdictOf(p.ci);
        return (
          <div key={m} className="grid grid-cols-[7rem_minmax(0,1fr)_9rem_9rem] items-center gap-4 border-b py-3 last:border-0 max-md:grid-cols-[6rem_minmax(0,1fr)_8rem]">
            <span className="flex items-center gap-1 text-sm font-medium">
              {METRICS[m].label} <MetricHelp metric={m} />
            </span>
            <div className="relative h-6" aria-hidden>
              <div className="absolute inset-y-0 left-1/2 w-px bg-border" />
              <div className="absolute top-1/2 h-2 -translate-y-1/2 rounded-full opacity-40" style={{ left: x(p.ci[0]), width: `calc(${x(p.ci[1])} - ${x(p.ci[0])})` }}>
                <div className={cn("size-full rounded-full", VERDICT[verdict].bar)} />
              </div>
              <div
                className={cn("absolute top-1/2 size-3 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-card", VERDICT[verdict].bar)}
                style={{ left: x(p.mean_diff) }}
              />
            </div>
            <div className="text-sm tabular">
              <div className="font-semibold">{signed(p.mean_diff)}</div>
              <div className="text-xs text-muted-foreground">
                [{signed(p.ci[0])}, {signed(p.ci[1])}]
              </div>
              <VerdictLabel verdict={verdict} className="text-xs" />
            </div>
            <div className="text-sm tabular max-md:hidden">
              <span className="text-good-foreground">{p.wins}</span> / <span className="text-critical-foreground">{p.losses}</span> /{" "}
              <span className="text-muted-foreground">{p.ties}</span>
              <div className="text-xs text-muted-foreground">P(B better) {fmt2(p.p_better)}</div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
