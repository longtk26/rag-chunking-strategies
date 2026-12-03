import { useMemo } from "react";
import type { TQuestionResult } from "@/types/api";
import { buildSegments, excerptWindows, type TMark, type TSegment, type TSpan } from "../lib/spans";

export type TBlock = { window: TSpan; segments: TSegment[] };

/** Splits one document into highlighted segments: everything, or only windows around the marks. */
export function useHighlightedDocument(result: TQuestionResult, docId: string, text: string, excerpt: boolean) {
  return useMemo(() => {
    const marks: TMark[] = [
      ...result.evidence.flatMap((e, i) => (e.doc === docId ? [{ start: e.start, end: e.end, kind: "evidence" as const, id: i }] : [])),
      ...result.retrieved.flatMap((r) => (r.doc_id === docId ? [{ start: r.start, end: r.end, kind: "retrieved" as const, id: r.rank }] : [])),
    ];
    const windows = excerpt && marks.length > 0 ? excerptWindows(marks, text.length) : [{ start: 0, end: text.length }];
    const blocks: TBlock[] = windows.map((w) => ({ window: w, segments: buildSegments(marks, w.start, w.end) }));
    return {
      blocks,
      evidenceCount: marks.filter((m) => m.kind === "evidence").length,
      retrievedCount: marks.filter((m) => m.kind === "retrieved").length,
    };
  }, [result, docId, text, excerpt]);
}
