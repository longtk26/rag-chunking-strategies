"use client";

import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { cn } from "@/lib/utils";

export type TOption = { value: string; label: string; disabled?: boolean; hint?: string };

type OptionSelectProps = {
  value: string | undefined;
  onChange: (value: string) => void;
  options: TOption[];
  placeholder?: string;
  className?: string;
  id?: string;
  "aria-label"?: string;
  "aria-invalid"?: boolean;
};

/** A shadcn Select fed by a plain option list (labels shown in the trigger, not raw values). */
export function OptionSelect({ value, onChange, options, placeholder = "Select…", className, ...rest }: OptionSelectProps) {
  return (
    <Select
      value={value ?? null}
      onValueChange={(v) => v !== null && onChange(String(v))}
      items={options.map((o) => ({ value: o.value, label: o.label }))}
    >
      <SelectTrigger className={cn("min-w-36", className)} id={rest.id} aria-label={rest["aria-label"]} aria-invalid={rest["aria-invalid"]}>
        <SelectValue placeholder={placeholder} />
      </SelectTrigger>
      <SelectContent>
        {options.map((o) => (
          <SelectItem key={o.value} value={o.value} disabled={o.disabled}>
            {o.label}
            {o.hint && <span className="ml-auto pl-3 text-xs text-muted-foreground">{o.hint}</span>}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}
