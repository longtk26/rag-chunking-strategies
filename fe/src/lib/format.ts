import type { TInterval } from "@/types/api";

export const fmt3 = (v: number | null | undefined) => (v == null ? "–" : v.toFixed(3));
export const fmt2 = (v: number | null | undefined) => (v == null ? "–" : v.toFixed(2));
export const pct = (v: number | null | undefined, digits = 0) => (v == null ? "–" : `${(v * 100).toFixed(digits)}%`);
export const int = (v: number | null | undefined) => (v == null ? "–" : Math.round(v).toLocaleString("en-US"));
export const signed = (v: number, digits = 3) => `${v > 0 ? "+" : v < 0 ? "−" : "±"}${Math.abs(v).toFixed(digits)}`;
export const ci = (c: TInterval | undefined) => (c ? `${c[0].toFixed(3)}–${c[1].toFixed(3)}` : "");

/** "large/02_recursive" -> "02 recursive" */
export const datasetLabel = (key: string) => key.split("/").pop()!.replace("_", " ").replaceAll("_", " ");

/** {size: 500, overlap: 50} -> "size=500 overlap=50" (the CLI's P= syntax) */
export const paramsLabel = (params: Record<string, unknown>) =>
  Object.entries(params)
    .map(([k, v]) => `${k}=${Array.isArray(v) ? v.join(",") : String(v)}`)
    .join(" ");

export function relativeTime(iso: string | null) {
  if (!iso) return "";
  const s = (Date.now() - new Date(iso).getTime()) / 1000;
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)} min ago`;
  if (s < 86400) return `${Math.floor(s / 3600)} h ago`;
  return new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short" });
}

export function duration(from: string | null, to: string | null) {
  if (!from || !to) return "";
  const s = (new Date(to).getTime() - new Date(from).getTime()) / 1000;
  return s < 60 ? `${s.toFixed(1)} s` : `${Math.floor(s / 60)} min ${Math.round(s % 60)} s`;
}
