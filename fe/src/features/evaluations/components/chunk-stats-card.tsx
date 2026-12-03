import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { fmt2, int } from "@/lib/format";
import type { TEvalRun, TRunMetrics } from "@/types/api";

type StatProps = { label: string; value: string; hint?: string };

function Stat({ label, value, hint }: StatProps) {
  return (
    <div className="flex flex-col gap-0.5">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="text-lg font-semibold tabular">{value}</dd>
      {hint && <dd className="text-xs text-muted-foreground">{hint}</dd>}
    </div>
  );
}

export function ChunkStatsCard({ run }: { run: TEvalRun & { metrics: TRunMetrics } }) {
  const { chunks, counts, timings, overall } = run.metrics;
  return (
    <Card>
      <CardHeader>
        <CardTitle>Chunks and cost</CardTitle>
        <CardDescription>What the strategy produced, and what each question costs the LLM.</CardDescription>
      </CardHeader>
      <CardContent>
        <dl className="grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-3">
          <Stat label="Chunks" value={int(chunks.count)} hint={`${int(counts.docs_indexed)} docs indexed`} />
          <Stat label="Chunks per doc" value={fmt2(chunks.per_doc)} hint={`k = ${run.k}`} />
          <Stat label="Chars read / question" value={int(overall.retrieved_chars)} hint="merged returned spans" />
          <Stat label="Mean chunk chars" value={int(chunks.text_chars_mean)} hint={`p50 ${int(chunks.text_chars_p50)} · p95 ${int(chunks.text_chars_p95)}`} />
          <Stat label="Largest chunk" value={int(chunks.text_chars_max)} />
          <Stat
            label="Returned span chars"
            value={int(chunks.returned_chars_mean)}
            hint={chunks.returned_chars_mean > chunks.text_chars_mean * 1.05 ? "bigger than the indexed text (window/parent)" : "same as indexed text"}
          />
          <Stat label="Questions" value={int(counts.questions)} hint={`${counts.unanswerable} unanswerable, not scored`} />
          <Stat label="Chunk + index time" value={`${(timings.chunk_s + timings.index_s).toFixed(2)} s`} />
          <Stat label="Search" value={`${timings.search_ms_per_query.toFixed(2)} ms`} hint="per question" />
        </dl>
      </CardContent>
    </Card>
  );
}
