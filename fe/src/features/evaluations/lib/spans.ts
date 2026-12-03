// Pure span helpers for highlighting evidence and retrieved chunks in a document.

export type TSpan = { start: number; end: number };
export type TMark = TSpan & { kind: "evidence" | "retrieved"; id: number }; // id: evidence index or retrieved rank

export type TSegment = TSpan & { evidence: number[]; retrieved: number[]; startsRank?: number };

export function mergeSpans(spans: TSpan[]): TSpan[] {
  const sorted = [...spans].filter((s) => s.end > s.start).sort((a, b) => a.start - b.start);
  const out: TSpan[] = [];
  for (const s of sorted) {
    const last = out[out.length - 1];
    if (last && s.start <= last.end) last.end = Math.max(last.end, s.end);
    else out.push({ ...s });
  }
  return out;
}

export function overlapLength(a: TSpan, spans: TSpan[]) {
  return mergeSpans(spans).reduce((sum, s) => sum + Math.max(0, Math.min(a.end, s.end) - Math.max(a.start, s.start)), 0);
}

/** Cut [from, to) into segments wherever a mark starts or ends; each segment lists the marks covering it. */
export function buildSegments(marks: TMark[], from: number, to: number): TSegment[] {
  const cuts = new Set([from, to]);
  for (const m of marks) {
    if (m.start > from && m.start < to) cuts.add(m.start);
    if (m.end > from && m.end < to) cuts.add(m.end);
  }
  const points = [...cuts].sort((a, b) => a - b);
  const segments: TSegment[] = [];
  for (let i = 0; i < points.length - 1; i++) {
    const [start, end] = [points[i], points[i + 1]];
    const covering = marks.filter((m) => m.start < end && m.end > start);
    const startsHere = marks.filter((m) => m.kind === "retrieved" && m.start === start).map((m) => m.id);
    segments.push({
      start,
      end,
      evidence: covering.filter((m) => m.kind === "evidence").map((m) => m.id),
      retrieved: covering.filter((m) => m.kind === "retrieved").map((m) => m.id),
      startsRank: startsHere.length ? Math.min(...startsHere) : undefined,
    });
  }
  return segments;
}

/** Windows of text around the marks (±pad chars), merged, so long documents show only what matters. */
export function excerptWindows(marks: TSpan[], textLength: number, pad = 400): TSpan[] {
  return mergeSpans(marks.map((m) => ({ start: Math.max(0, m.start - pad), end: Math.min(textLength, m.end + pad) })));
}
