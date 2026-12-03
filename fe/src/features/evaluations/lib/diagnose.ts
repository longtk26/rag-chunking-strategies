import type { TQuestionResult } from "@/types/api";
import { overlapLength } from "./spans";

export type TDiagnosis = { title: string; detail: string; fix: string };

/** Per evidence item: the share of its characters inside some retrieved span. */
export function evidenceCoverage(r: TQuestionResult) {
  return r.evidence.map((e) => {
    const inDoc = r.retrieved.filter((x) => x.doc_id === e.doc);
    const len = Math.max(1, e.end - e.start);
    return overlapLength(e, inDoc) / len;
  });
}

/**
 * A first guess at the failure type (the four types in docs/evaluation.md, step 5).
 * It is a heuristic: read the highlighted text to confirm.
 */
export function diagnose(r: TQuestionResult): TDiagnosis | null {
  if (r.recall === null) return null;
  const cov = evidenceCoverage(r);
  if (r.complete) return null;

  const cut = r.evidence.some((e, i) => {
    if (cov[i] <= 0 || cov[i] >= 0.9) return false;
    // a retrieved span boundary falls inside the evidence
    return r.retrieved.some((x) => x.doc_id === e.doc && ((x.start > e.start && x.start < e.end) || (x.end > e.start && x.end < e.end)));
  });
  if (cut) {
    return {
      title: "Evidence cut in half",
      detail: "A retrieved chunk covers part of the evidence and its boundary falls inside it.",
      fix: "Overlap, or cut at sentence / structure boundaries.",
    };
  }
  if (r.evidence.length > 1 && cov.some((c) => c >= 0.9) && cov.some((c) => c < 0.5)) {
    return {
      title: "Found part of a multi-hop answer",
      detail: `${cov.filter((c) => c >= 0.9).length} of ${cov.length} evidence items were retrieved; the others were not.`,
      fix: "Chunks that carry their own context (headings, contextual headers, propositions) help the missing hops match.",
    };
  }
  const near = r.evidence.some((e) =>
    r.retrieved.some((x) => x.doc_id === e.doc && Math.min(Math.abs(x.end - e.start), Math.abs(x.start - e.end)) < 1500),
  );
  if (near) {
    return {
      title: "Right section, wrong chunk",
      detail: "A retrieved chunk sits close to the evidence (within 1,500 chars) but doesn't cover it.",
      fix: "A bigger returned span: sentence window or parent-child.",
    };
  }
  const sameDoc = r.evidence.some((e) => r.retrieved.some((x) => x.doc_id === e.doc));
  return {
    title: sameDoc ? "Evidence never retrieved" : "Wrong documents retrieved",
    detail: sameDoc
      ? "Chunks from the right document were retrieved, but none near the evidence."
      : "No retrieved chunk comes from a document that holds the evidence.",
    fix: "If the evidence uses 'it' or 'the company', add heading paths or contextual headers. If the question paraphrases it, try the dense retriever (a retrieval problem, not a chunking one).",
  };
}
