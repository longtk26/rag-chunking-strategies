"use client";

import { Controller, useFormContext } from "react-hook-form";
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import { OptionSelect } from "@/components/shared/option-select";
import type { TParamsSchema } from "@/types/api";
import { fieldKind, type TFormParams } from "../schemas/params-schema";

type ParamsFieldsProps = { schema: TParamsSchema | undefined; columns?: 1 | 2 };

/** Renders one input per strategy param, from the JSON Schema the API sends. Reads `strategy_params` from the parent form. */
export function ParamsFields({ schema, columns = 2 }: ParamsFieldsProps) {
  const { control } = useFormContext<{ strategy_params: TFormParams }>();
  const entries = Object.entries(schema?.properties ?? {});
  if (entries.length === 0) return <p className="text-sm text-muted-foreground">This strategy has no settings.</p>;

  return (
    <FieldGroup className={columns === 2 ? "grid gap-4 sm:grid-cols-2" : "grid gap-4"}>
      {entries.map(([key, p]) => {
        const kind = fieldKind(p);
        const id = `param-${key}`;
        const range = [p.minimum !== undefined && `min ${p.minimum}`, p.maximum !== undefined && `max ${p.maximum}`].filter(Boolean).join(", ");
        const description = (p.description ?? "").replaceAll("`", "");
        return (
          <Controller
            key={key}
            name={`strategy_params.${key}`}
            control={control}
            render={({ field, fieldState }) =>
              kind === "boolean" ? (
                <Field orientation="horizontal" data-invalid={fieldState.invalid} className="rounded-lg border p-3">
                  <Switch id={id} checked={Boolean(field.value)} onCheckedChange={field.onChange} />
                  <div className="flex flex-col gap-0.5">
                    <FieldLabel htmlFor={id}>{p.title ?? key}</FieldLabel>
                    {description && <FieldDescription>{description}</FieldDescription>}
                  </div>
                </Field>
              ) : (
                <Field data-invalid={fieldState.invalid} className={kind === "json-list" && columns === 2 ? "sm:col-span-2" : undefined}>
                  <FieldLabel htmlFor={id}>
                    {p.title ?? key} <span className="font-mono text-xs font-normal text-muted-foreground">{key}</span>
                  </FieldLabel>
                  {kind === "enum" ? (
                    <OptionSelect
                      id={id}
                      value={String(field.value)}
                      onChange={field.onChange}
                      options={(p.enum ?? []).map((v) => ({ value: String(v), label: String(v) }))}
                      aria-invalid={fieldState.invalid}
                    />
                  ) : kind === "json-list" ? (
                    <Textarea id={id} rows={2} className="font-mono text-xs" placeholder="empty = default" {...field} value={String(field.value ?? "")} aria-invalid={fieldState.invalid} />
                  ) : kind === "integer" || kind === "number" ? (
                    <Input
                      id={id}
                      type="number"
                      inputMode="decimal"
                      step={kind === "integer" ? 1 : "any"}
                      className="tabular"
                      name={field.name}
                      ref={field.ref}
                      onBlur={field.onBlur}
                      value={field.value === undefined || Number.isNaN(field.value) ? "" : String(field.value)}
                      onChange={(e) => field.onChange(e.target.value === "" ? Number.NaN : e.target.valueAsNumber)}
                      aria-invalid={fieldState.invalid}
                    />
                  ) : (
                    <Input id={id} {...field} value={String(field.value ?? "")} aria-invalid={fieldState.invalid} />
                  )}
                  <FieldDescription>
                    {description}
                    {range && <span className="ml-1 tabular">({range})</span>}
                  </FieldDescription>
                  <FieldError errors={[fieldState.error]} />
                </Field>
              )
            }
          />
        );
      })}
    </FieldGroup>
  );
}
