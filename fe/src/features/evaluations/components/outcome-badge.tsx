import { Ban, CircleCheck, CircleDashed, CircleX } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { TQuestionResult } from "@/types/api";

/** Same buckets as the API's `outcome` filter: miss = no evidence item ≥ 50% covered,
 * partial = a hit but not complete, complete = every item ≥ 90% covered. */
export function outcomeOf(r: Pick<TQuestionResult, "recall" | "hit" | "complete">) {
  if (r.recall === null) return "unanswerable" as const;
  if (r.complete) return "complete" as const;
  if (r.hit) return "partial" as const;
  return "miss" as const;
}

const OUTCOME = {
  complete: { label: "Complete", icon: CircleCheck, className: "text-good-foreground" },
  partial: { label: "Partial", icon: CircleDashed, className: "text-warning-foreground" },
  miss: { label: "Miss", icon: CircleX, className: "text-critical-foreground" },
  unanswerable: { label: "No evidence", icon: Ban, className: "text-muted-foreground" },
};

export function OutcomeBadge({ result }: { result: Pick<TQuestionResult, "recall" | "hit" | "complete"> }) {
  const o = OUTCOME[outcomeOf(result)];
  return (
    <Badge variant="outline" className={o.className}>
      <o.icon />
      {o.label}
    </Badge>
  );
}
