import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import type { TChunk } from "@/types/api";

type ChunkListProps = { text: string; chunks: TChunk[]; activeChunk: number | null; onHover: (index: number | null) => void };

/** Every chunk as indexed (chunk.text), with its span and anything extra the strategy attached. */
export function ChunkList({ text, chunks, activeChunk, onHover }: ChunkListProps) {
  return (
    <ol className="flex flex-col gap-3">
      {chunks.slice(0, 200).map((c) => {
        const verbatim = c.text === text.slice(c.start, c.end);
        const widened = c.context_start !== c.start || c.context_end !== c.end;
        return (
          <li
            key={c.index}
            onMouseEnter={() => onHover(c.index)}
            onMouseLeave={() => onHover(null)}
            className={cn("rounded-lg border p-3", activeChunk === c.index && "ring-2 ring-ring")}
          >
            <div className="mb-2 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
              <span className="rounded bg-foreground px-1.5 font-semibold text-background tabular">{c.index}</span>
              <span className="font-mono tabular">
                {c.start}–{c.end}
              </span>
              <span className="tabular">{c.text.length} chars</span>
              {!verbatim && <Badge variant="secondary">text rewritten</Badge>}
              {widened && (
                <Badge variant="outline">
                  returns {c.context_start}–{c.context_end} ({c.context_end - c.context_start} chars)
                </Badge>
              )}
            </div>
            <p className="line-clamp-6 font-mono text-xs leading-relaxed whitespace-pre-wrap">{c.text}</p>
            {Object.keys(c.meta).length > 0 && (
              <pre className="mt-2 overflow-x-auto rounded bg-muted p-2 font-mono text-[11px]">{JSON.stringify(c.meta)}</pre>
            )}
          </li>
        );
      })}
      {chunks.length > 200 && <li className="text-center text-xs text-muted-foreground">First 200 of {chunks.length} chunks.</li>}
    </ol>
  );
}
