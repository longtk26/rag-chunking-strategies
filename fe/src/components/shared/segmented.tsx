"use client";

import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";

type SegmentedProps<T extends string> = {
  value: T;
  onChange: (value: T) => void;
  options: { value: T; label: string }[];
  "aria-label": string;
};

/** Single-choice segmented control on top of shadcn ToggleGroup. */
export function Segmented<T extends string>({ value, onChange, options, ...rest }: SegmentedProps<T>) {
  return (
    <ToggleGroup
      variant="outline"
      size="sm"
      value={[value]}
      onValueChange={(v) => v[0] && onChange(v[0] as T)}
      aria-label={rest["aria-label"]}
    >
      {options.map((o) => (
        <ToggleGroupItem key={o.value} value={o.value} className="px-2.5">
          {o.label}
        </ToggleGroupItem>
      ))}
    </ToggleGroup>
  );
}
