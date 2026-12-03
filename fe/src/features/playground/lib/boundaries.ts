import type { TChunk } from "@/types/api";

export type TBoundarySegment = { start: number; end: number; chunks: number[]; startsChunk?: number };

/** Cut the text wherever a chunk starts or ends; each segment lists the chunks covering it (0 = gap, 2+ = overlap). */
export function boundarySegments(chunks: TChunk[], textLength: number, upTo: number): TBoundarySegment[] {
  const end = Math.min(textLength, upTo);
  const cuts = new Set([0, end]);
  for (const c of chunks) {
    if (c.start < end) cuts.add(c.start);
    if (c.end < end) cuts.add(c.end);
  }
  const points = [...cuts].sort((a, b) => a - b);
  const out: TBoundarySegment[] = [];
  for (let i = 0; i < points.length - 1; i++) {
    const [s, e] = [points[i], points[i + 1]];
    if (e <= s) continue;
    const covering = chunks.filter((c) => c.start < e && c.end > s).map((c) => c.index);
    const starts = chunks.find((c) => c.start === s);
    out.push({ start: s, end: e, chunks: covering, startsChunk: starts?.index });
  }
  return out;
}

/** Histogram of chunk lengths in `bins` equal-width buckets. */
export function sizeHistogram(chunks: TChunk[], bins = 12) {
  const sizes = chunks.map((c) => c.text.length);
  if (sizes.length === 0) return [];
  const max = Math.max(...sizes);
  const width = Math.max(1, Math.ceil((max + 1) / bins));
  const counts = Array.from({ length: Math.ceil((max + 1) / width) }, (_, i) => ({ range: `${i * width}–${(i + 1) * width - 1}`, from: i * width, chunks: 0 }));
  for (const s of sizes) counts[Math.floor(s / width)].chunks += 1;
  return counts;
}
