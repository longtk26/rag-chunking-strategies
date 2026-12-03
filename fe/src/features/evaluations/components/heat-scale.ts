// Sequential blue ramp (one hue, light -> dark). Classes are literal so Tailwind sees them.
const STEPS = [
  "bg-seq-100 text-foreground",
  "bg-seq-200 text-foreground",
  "bg-seq-300 text-foreground",
  "bg-seq-400 text-on-seq-dark",
  "bg-seq-500 text-on-seq-dark",
  "bg-seq-600 text-on-seq-dark",
  "bg-seq-700 text-on-seq-dark",
];

export function heatClass(value: number, max: number) {
  const t = Math.min(1, Math.max(0, value / max));
  return STEPS[Math.min(STEPS.length - 1, Math.floor(t * STEPS.length))];
}

export const HEAT_STEPS = STEPS;
