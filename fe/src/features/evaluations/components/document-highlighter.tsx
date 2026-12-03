"use client";

import { Fragment } from "react";
import { cn } from "@/lib/utils";
import type { TQuestionResult } from "@/types/api";
import { useHighlightedDocument } from "../hooks/use-highlighted-document";
import type { TSegment } from "../lib/spans";

type DocumentHighlighterProps = {
  result: TQuestionResult;
  doc: { id: string; title: string; text: string };
  excerpt: boolean;
  activeRank: number | null;
};

function segmentClass(s: TSegment, activeRank: number | null) {
  const ev = s.evidence.length > 0;
  const re = s.retrieved.length > 0;
  const active = activeRank !== null && s.retrieved.includes(activeRank);
  return cn(
    "rounded-[2px] box-decoration-clone",
    ev && "underline decoration-evidence decoration-[3px] underline-offset-4",
    ev && !re && "bg-evidence/20",
    re && !active && "bg-retrieved/15",
    active && "bg-retrieved/40",
  );
}

/** The document text with gold evidence (amber underline) and retrieved chunks (blue background). */
export function DocumentHighlighter({ result, doc, excerpt, activeRank }: DocumentHighlighterProps) {
  const { blocks } = useHighlightedDocument(result, doc.id, doc.text, excerpt);
  return (
    <div className="font-mono text-[13px] leading-7 break-words whitespace-pre-wrap">
      {blocks.map((b, bi) => (
        <Fragment key={b.window.start}>
          {bi === 0 && b.window.start > 0 && <Gap chars={b.window.start} />}
          {bi > 0 && <Gap chars={b.window.start - blocks[bi - 1].window.end} />}
          {b.segments.map((s) => (
            <span key={s.start} className={segmentClass(s, activeRank)} data-ranks={s.retrieved.join(",") || undefined}>
              {s.startsRank !== undefined && (
                <span className="mr-0.5 inline-block rounded bg-retrieved px-1 align-[1px] font-sans text-[10px] leading-4 font-semibold text-on-seq-dark not-italic no-underline">
                  #{s.startsRank}
                </span>
              )}
              {doc.text.slice(s.start, s.end)}
            </span>
          ))}
          {bi === blocks.length - 1 && b.window.end < doc.text.length && <Gap chars={doc.text.length - b.window.end} />}
        </Fragment>
      ))}
    </div>
  );
}

function Gap({ chars }: { chars: number }) {
  return (
    <span className="my-2 block border-y border-dashed py-1 text-center font-sans text-xs text-muted-foreground select-none">
      … {chars.toLocaleString("en-US")} characters …
    </span>
  );
}
