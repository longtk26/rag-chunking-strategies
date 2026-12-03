import type { ReactNode } from "react";
import { CircleHelp } from "lucide-react";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";

type HelpHintProps = { children: ReactNode; label?: string };

/** A small "?" that explains a term on hover or focus. */
export function HelpHint({ children, label = "What is this?" }: HelpHintProps) {
  return (
    <Tooltip>
      <TooltipTrigger
        aria-label={label}
        className="inline-flex size-4 items-center justify-center rounded-full text-muted-foreground hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
      >
        <CircleHelp className="size-3.5" />
      </TooltipTrigger>
      <TooltipContent className="max-w-xs text-left leading-relaxed">{children}</TooltipContent>
    </Tooltip>
  );
}
