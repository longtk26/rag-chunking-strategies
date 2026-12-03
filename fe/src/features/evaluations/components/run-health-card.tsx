"use client";

import Link from "next/link";
import { CircleAlert, CircleCheck, Info, TriangleAlert } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import type { TEvalRun, TRunMetrics } from "@/types/api";
import { useRunHealth, type THealthLevel } from "../hooks/use-run-health";

const LEVEL: Record<THealthLevel, { icon: typeof Info; className: string; label: string }> = {
  good: { icon: CircleCheck, className: "text-good-foreground", label: "OK" },
  warning: { icon: TriangleAlert, className: "text-warning-foreground", label: "Check" },
  critical: { icon: CircleAlert, className: "text-critical-foreground", label: "Problem" },
  info: { icon: Info, className: "text-muted-foreground", label: "Note" },
};

export function RunHealthCard({ run }: { run: TEvalRun & { metrics: TRunMetrics } }) {
  const { checks } = useRunHealth(run);
  return (
    <Card>
      <CardHeader>
        <CardTitle>Is this result OK?</CardTitle>
        <CardDescription>Automatic checks from the evaluation guide.</CardDescription>
      </CardHeader>
      <CardContent>
        <ul className="flex flex-col divide-y">
          {checks.map((c) => {
            const l = LEVEL[c.level];
            return (
              <li key={c.id} className="flex gap-3 py-3 first:pt-0 last:pb-0">
                <l.icon className={cn("mt-0.5 size-4 shrink-0", l.className)} aria-hidden />
                <div className="min-w-0 flex-1 text-sm">
                  <div className="font-medium">
                    <span className={cn("mr-1.5 text-xs font-semibold uppercase", l.className)}>{l.label}</span>
                    {c.title}
                  </div>
                  <p className="text-pretty text-muted-foreground">{c.detail}</p>
                  {c.href && (
                    <Button variant="link" size="sm" className="h-auto px-0" nativeButton={false} render={<Link href={c.href} />}>
                      {c.hrefLabel} →
                    </Button>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      </CardContent>
    </Card>
  );
}
