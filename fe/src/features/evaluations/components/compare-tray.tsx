"use client";

import Link from "next/link";
import { GitCompareArrows, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useClearCompare, useCompareIds } from "@/store/ui-store";

/** Floating bar that appears once runs are picked for comparison. */
export function CompareTray() {
  const ids = useCompareIds();
  const clear = useClearCompare();
  if (ids.length === 0) return null;
  const [a, b] = [...ids].sort((x, y) => x - y);
  return (
    <div className="sticky bottom-4 z-20 mx-auto flex w-fit items-center gap-3 rounded-xl border bg-popover px-4 py-2 text-sm shadow-lg">
      <span>
        {ids.length === 1 ? (
          <>Run #{ids[0]} picked. Pick one more run on the same dataset.</>
        ) : (
          <>
            Compare run #{a} (A) with run #{b} (B)
          </>
        )}
      </span>
      {ids.length === 2 && (
        <Button size="sm" nativeButton={false} render={<Link href={`/compare?a=${a}&b=${b}`} />}>
          <GitCompareArrows />
          Compare
        </Button>
      )}
      <Button variant="ghost" size="icon-sm" onClick={clear} aria-label="Clear selection">
        <X />
      </Button>
    </div>
  );
}
