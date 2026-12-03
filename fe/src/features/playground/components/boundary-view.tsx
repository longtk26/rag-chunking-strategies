"use client";

import { useMemo, useState } from "react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type { TChunk } from "@/types/api";
import { boundarySegments } from "../lib/boundaries";

const STEP = 40; // chunks rendered per "show more"

type BoundaryViewProps = { text: string; chunks: TChunk[]; activeChunk: number | null; onHover: (index: number | null) => void };

/** The source text with each chunk's span shaded, alternating two hues; overlaps are darker, gaps unshaded. */
export function BoundaryView({ text, chunks, activeChunk, onHover }: BoundaryViewProps) {
  const [shown, setShown] = useState(STEP);
  const upTo = shown >= chunks.length ? text.length : chunks[shown - 1].end;
  const segments = useMemo(() => boundarySegments(chunks, text.length, upTo), [chunks, text.length, upTo]);

  return (
    <div>
      <div className="font-mono text-[13px] leading-7 break-words whitespace-pre-wrap">
        {segments.map((s) => {
          const n = s.chunks.length;
          const active = activeChunk !== null && s.chunks.includes(activeChunk);
          return (
            <span
              key={s.start}
              onMouseEnter={() => n && onHover(s.chunks[s.chunks.length - 1])}
              onMouseLeave={() => onHover(null)}
              className={cn(
                "box-decoration-clone",
                n === 0 && "text-muted-foreground line-through decoration-critical/60",
                n === 1 && (s.chunks[0] % 2 === 0 ? "bg-chunk-a/15" : "bg-chunk-b/20"),
                n >= 2 && "bg-chunk-a/35 underline decoration-chunk-b decoration-2 underline-offset-4",
                active && "outline-2 outline-ring",
              )}
            >
              {s.startsChunk !== undefined && (
                <span className="mr-0.5 inline-block rounded bg-foreground px-1 align-[1px] font-sans text-[10px] leading-4 font-semibold text-background no-underline">
                  {s.startsChunk}
                </span>
              )}
              {text.slice(s.start, s.end)}
            </span>
          );
        })}
      </div>
      {shown < chunks.length && (
        <div className="mt-4 flex items-center justify-center gap-3 text-sm text-muted-foreground">
          Showing {shown} of {chunks.length} chunks
          <Button variant="outline" size="sm" onClick={() => setShown(shown + STEP)}>
            Show {Math.min(STEP, chunks.length - shown)} more
          </Button>
          <Button variant="ghost" size="sm" onClick={() => setShown(chunks.length)}>
            Show all
          </Button>
        </div>
      )}
    </div>
  );
}
