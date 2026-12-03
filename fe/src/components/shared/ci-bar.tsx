import type { TInterval } from "@/types/api";
import { cn } from "@/lib/utils";

type CiBarProps = { value: number; ci?: TInterval; max?: number; className?: string };

/** A value on a 0..max track with its 95% confidence interval drawn as a band. */
export function CiBar({ value, ci, max = 1, className }: CiBarProps) {
  const x = (v: number) => `${Math.min(100, Math.max(0, (v / max) * 100))}%`;
  return (
    <div className={cn("relative h-2 w-full rounded-full bg-muted", className)} aria-hidden>
      {ci && (
        <div
          className="absolute inset-y-0 rounded-full bg-seq-300"
          style={{ left: x(ci[0]), width: `calc(${x(ci[1])} - ${x(ci[0])})` }}
        />
      )}
      <div
        className="absolute top-1/2 size-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-seq-600 ring-2 ring-card"
        style={{ left: x(value) }}
      />
    </div>
  );
}
