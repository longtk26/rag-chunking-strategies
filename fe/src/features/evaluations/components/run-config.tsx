import { Badge } from "@/components/ui/badge";
import { paramsLabel } from "@/lib/format";
import type { TEvalRun } from "@/types/api";

/** "fixed_size  size=500 overlap=50" as a compact two-line label. */
export function RunStrategyLabel({ run }: { run: TEvalRun }) {
  const params = paramsLabel(run.strategy_params);
  return (
    <div className="min-w-0">
      <div className="flex items-center gap-1.5 font-medium">
        {run.strategy}
        {run.label && (
          <Badge variant="secondary" className="font-normal">
            {run.label}
          </Badge>
        )}
      </div>
      {params && <div className="truncate font-mono text-xs text-muted-foreground" title={params}>{params}</div>}
    </div>
  );
}
