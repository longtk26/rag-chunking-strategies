import type { TMetricName } from "@/types/api";

/** What each metric means, from docs/evaluation.md. Shown in tooltips across the UI. */
export const METRICS: Record<TMetricName, { label: string; question: string; formula: string; watch: string }> = {
  recall: {
    label: "Recall",
    question: "Did we fetch the evidence?",
    formula: "evidence ∩ retrieved / evidence",
    watch: "Bigger chunks or a larger k raise it for free. Compare at equal chunk size.",
  },
  precision: {
    label: "Precision",
    question: "How much of what we fetched is useful?",
    formula: "evidence ∩ retrieved / retrieved",
    watch: "Usually 0.05–0.25. It is the cost side of recall.",
  },
  iou: {
    label: "IoU",
    question: "Recall and precision at once",
    formula: "evidence ∩ retrieved / evidence ∪ retrieved",
    watch: "Small numbers. Compare runs relative to each other.",
  },
  hit: {
    label: "Hit",
    question: "Did we find anything useful?",
    formula: "some evidence item ≥ 50% covered",
    watch: "Lenient.",
  },
  complete: {
    label: "Complete",
    question: "Did we find everything needed?",
    formula: "every evidence item ≥ 90% covered",
    watch: "Strict. The best single signal for multi-hop questions.",
  },
  mrr: {
    label: "MRR",
    question: "Is the right chunk near the top?",
    formula: "1 / rank of the first matching chunk",
    watch: "Matters when you keep only 1–2 chunks.",
  },
};

export const METRIC_ORDER: TMetricName[] = ["recall", "complete", "hit", "mrr", "precision", "iou"];

/** Question types used by the datasets, with what each one stresses. */
export const QUESTION_TYPES: Record<string, string> = {
  single: "One evidence span inside one place",
  boundary: "Evidence long enough to be cut by a chunk boundary",
  multi: "Needs several evidence spans (watch Complete)",
  context: "Evidence only makes sense with surrounding context",
  coref: "Evidence refers back with 'it', 'the company'…",
  aggregate: "Needs a whole table or list",
  unanswerable: "No evidence: excluded from retrieval metrics",
};
