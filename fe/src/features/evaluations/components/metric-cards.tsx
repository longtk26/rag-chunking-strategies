import { CiBar } from "@/components/shared/ci-bar";
import { MetricHelp } from "@/components/shared/metric-help";
import { ci, fmt3 } from "@/lib/format";
import { METRIC_ORDER, METRICS } from "@/lib/metrics";
import type { TRunMetrics } from "@/types/api";

/** One tile per metric: value, 95% CI as text and as a band on a 0..1 track. */
export function MetricCards({ metrics }: { metrics: TRunMetrics }) {
  const o = metrics.overall;
  return (
    <div className="grid grid-cols-2 gap-px overflow-hidden rounded-xl border bg-border md:grid-cols-3 xl:grid-cols-6">
      {METRIC_ORDER.map((name) => {
        const interval = o[`${name}_ci`];
        return (
          <div key={name} className="flex flex-col gap-2 bg-card p-4">
            <div className="flex items-center gap-1 text-sm text-muted-foreground">
              {METRICS[name].label}
              <MetricHelp metric={name} />
            </div>
            <div className="text-2xl font-semibold tabular">{fmt3(o[name])}</div>
            <CiBar value={o[name]} ci={interval} />
            <div className="text-xs text-muted-foreground tabular">{interval ? `95% CI ${ci(interval)}` : " "}</div>
          </div>
        );
      })}
    </div>
  );
}
