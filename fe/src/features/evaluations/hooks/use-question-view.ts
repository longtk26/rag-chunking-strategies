import { useMemo, useState } from "react";
import { useParams } from "next/navigation";
import { diagnose, evidenceCoverage } from "../lib/diagnose";
import { overlapLength } from "../lib/spans";
import { useQuestionResults } from "./use-question-results";
import { useQuestionDetail } from "./use-runs";

/** State and derived data for the question page. */
export function useQuestionView() {
  const params = useParams<{ id: string; qid: string }>();
  const runId = Number(params.id);
  const questionId = decodeURIComponent(params.qid);
  const detail = useQuestionDetail(runId, questionId);
  const list = useQuestionResults(runId, true); // same filters as the run page, for prev / next

  const [excerpt, setExcerpt] = useState(true);
  const [activeRank, setActiveRank] = useState<number | null>(null);
  const [docTab, setDocTab] = useState<string | null>(null);

  const derived = useMemo(() => {
    const d = detail.data;
    if (!d) return null;
    const r = d.result;
    const evidenceDocs = new Set(r.evidence.map((e) => e.doc));
    const bestRank = (id: string) => Math.min(...r.retrieved.filter((x) => x.doc_id === id).map((x) => x.rank), Infinity);
    // documents holding evidence first, then the others by their best retrieved rank
    const documents = [...d.documents].sort(
      (a, b) => Number(evidenceDocs.has(b.id)) - Number(evidenceDocs.has(a.id)) || bestRank(a.id) - bestRank(b.id),
    );
    const retrieved = r.retrieved.map((x) => ({
      ...x,
      evidenceChars: overlapLength(x, r.evidence.filter((e) => e.doc === x.doc_id)),
      holdsEvidenceDoc: evidenceDocs.has(x.doc_id),
    }));
    return { documents, retrieved, coverage: evidenceCoverage(r), diagnosis: diagnose(r) };
  }, [detail.data]);

  const items = list.query.data?.items ?? [];
  const index = items.findIndex((x) => x.question_id === questionId);
  const qs = list.search ? `?${list.search}` : "";
  const hrefFor = (qid: string | undefined) => (qid ? `/runs/${runId}/questions/${encodeURIComponent(qid)}${qs}` : undefined);

  const activeDoc = docTab ?? derived?.documents[0]?.id ?? null;
  return {
    runId,
    questionId,
    detail,
    derived,
    excerpt,
    setExcerpt,
    activeRank,
    setActiveRank,
    activeDoc,
    setDocTab,
    /** jump to a retrieved chunk: open its document tab and mark it */
    focusChunk: (docId: string, rank: number) => {
      setDocTab(docId);
      setActiveRank(rank);
    },
    backHref: `/runs/${runId}${qs}`,
    prevHref: index > 0 ? hrefFor(items[index - 1]?.question_id) : undefined,
    nextHref: index >= 0 ? hrefFor(items[index + 1]?.question_id) : undefined,
    position: index >= 0 ? `${list.page * 20 + index + 1} of ${list.total}` : undefined,
  };
}
