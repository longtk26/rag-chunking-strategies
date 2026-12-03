import { METRICS } from "@/lib/metrics";
import type { TMetricName } from "@/types/api";
import { HelpHint } from "./help-hint";

export function MetricHelp({ metric }: { metric: TMetricName }) {
  const m = METRICS[metric];
  return (
    <HelpHint label={`About ${m.label}`}>
      <span className="block font-medium">{m.question}</span>
      <span className="block font-mono text-xs opacity-80">{m.formula}</span>
      <span className="mt-1 block opacity-80">{m.watch}</span>
    </HelpHint>
  );
}
