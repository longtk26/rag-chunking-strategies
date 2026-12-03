import { CircleCheck, CircleX, Clock, LoaderCircle } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { TRunStatus } from "@/types/api";

const STATUS = {
  completed: { label: "Completed", icon: CircleCheck, className: "text-good-foreground" },
  failed: { label: "Failed", icon: CircleX, className: "text-critical-foreground" },
  running: { label: "Running", icon: LoaderCircle, className: "text-primary [&>svg]:animate-spin" },
  pending: { label: "Pending", icon: Clock, className: "text-muted-foreground" },
} as const;

export function StatusBadge({ status, progress }: { status: TRunStatus; progress?: number }) {
  const s = STATUS[status] ?? STATUS.pending;
  const Icon = s.icon;
  return (
    <Badge variant="outline" className={s.className}>
      <Icon />
      {s.label}
      {status === "running" && progress !== undefined && <span className="tabular">{Math.round(progress * 100)}%</span>}
    </Badge>
  );
}
