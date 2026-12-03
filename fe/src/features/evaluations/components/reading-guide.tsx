import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

const STEPS = [
  { title: "Trust the evaluator", body: "make sanity in be/ must pass all 5 checks before any number means anything." },
  { title: "Beat the baseline", body: "Fixed-size 500/50 with BM25 at k=5 is the bar. A strategy should beat it on its target dataset." },
  { title: "Is the gap real?", body: "Overlapping CIs mean you don't know yet. Use Compare: B is better when the CI of the difference sits above 0." },
  { title: "Keep it fair", body: "Same dataset, seed, question count, retriever and k. Similar chunk size and chars read." },
  { title: "Read the failures", body: "Open the worst questions. Name the failure: cut evidence, wrong chunk, missing words, vocabulary." },
];

/** The checklist from docs/evaluation.md, condensed. */
export function ReadingGuide() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Is a result OK?</CardTitle>
        <CardDescription>The five steps from docs/evaluation.md.</CardDescription>
      </CardHeader>
      <CardContent>
        <ol className="flex flex-col gap-3">
          {STEPS.map((s, i) => (
            <li key={s.title} className="flex gap-3">
              <span className="flex size-6 shrink-0 items-center justify-center rounded-full bg-muted text-xs font-semibold tabular">
                {i + 1}
              </span>
              <div className="text-sm">
                <div className="font-medium">{s.title}</div>
                <div className="text-pretty text-muted-foreground">{s.body}</div>
              </div>
            </li>
          ))}
        </ol>
      </CardContent>
    </Card>
  );
}
