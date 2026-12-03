import { z } from "zod";
import type { TJsonSchemaProperty, TParamsSchema } from "@/types/api";

/**
 * The backend describes each strategy's params as JSON Schema (from its pydantic
 * Params model). We turn it into a Zod schema so the form validates the same
 * bounds before sending. Cross-field rules (e.g. overlap < size) stay on the
 * server: its 400 INVALID_STRATEGY_PARAMS errors are mapped back onto fields.
 */

/** Form-side value of one param. Arrays are edited as JSON text. */
export type TFormParamValue = string | number | boolean;
export type TFormParams = Record<string, TFormParamValue>;

export type TFieldKind = "integer" | "number" | "enum" | "boolean" | "json-list" | "text";

export function fieldKind(p: TJsonSchemaProperty): TFieldKind {
  const prop = p.anyOf?.find((x) => x.type !== "null") ?? p;
  if (prop.enum) return "enum";
  if (prop.type === "integer") return "integer";
  if (prop.type === "number") return "number";
  if (prop.type === "boolean") return "boolean";
  if (prop.type === "array") return "json-list";
  return "text";
}

function fieldSchema(p: TJsonSchemaProperty): z.ZodType<TFormParamValue> {
  const kind = fieldKind(p);
  if (kind === "integer" || kind === "number") {
    let s = z.number({ error: "Enter a number" });
    if (kind === "integer") s = s.int("Whole numbers only");
    if (p.minimum !== undefined) s = s.min(p.minimum, `At least ${p.minimum}`);
    if (p.maximum !== undefined) s = s.max(p.maximum, `At most ${p.maximum}`);
    if (p.exclusiveMinimum !== undefined) s = s.gt(p.exclusiveMinimum, `More than ${p.exclusiveMinimum}`);
    if (p.exclusiveMaximum !== undefined) s = s.lt(p.exclusiveMaximum, `Less than ${p.exclusiveMaximum}`);
    return s;
  }
  if (kind === "enum") return z.enum((p.enum ?? []).map(String) as [string, ...string[]]);
  if (kind === "boolean") return z.boolean();
  if (kind === "json-list") {
    return z.string().refine((text) => {
      if (text.trim() === "") return true; // empty = server default
      try {
        const v: unknown = JSON.parse(text);
        return Array.isArray(v) && v.every((x) => typeof x === "string");
      } catch {
        return false;
      }
    }, 'A JSON list of strings, e.g. ["\\n\\n", "\\n", " "]');
  }
  return z.string();
}

export function buildParamsSchema(schema: TParamsSchema | undefined) {
  const shape: Record<string, z.ZodType<TFormParamValue>> = {};
  for (const [key, p] of Object.entries(schema?.properties ?? {})) shape[key] = fieldSchema(p);
  return z.object(shape);
}

/** API values -> form values (lists become JSON text). */
export function toFormParams(schema: TParamsSchema | undefined, values: Record<string, unknown>): TFormParams {
  const out: TFormParams = {};
  for (const [key, p] of Object.entries(schema?.properties ?? {})) {
    const v = values[key] ?? p.default;
    out[key] = fieldKind(p) === "json-list" ? (v == null ? "" : JSON.stringify(v)) : ((v ?? "") as TFormParamValue);
  }
  return out;
}

/** Form values -> API values (JSON text becomes a list; empty list text is left out). */
export function fromFormParams(schema: TParamsSchema | undefined, values: TFormParams): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const [key, p] of Object.entries(schema?.properties ?? {})) {
    const v = values[key];
    if (fieldKind(p) === "json-list") {
      if (typeof v === "string" && v.trim() !== "") out[key] = JSON.parse(v);
    } else if (v !== undefined && v !== "") out[key] = v;
  }
  return out;
}

/** Validates params for the chosen strategy inside a parent form schema's superRefine. */
export function refineParams(schema: TParamsSchema | undefined, params: TFormParams, ctx: z.RefinementCtx, path: string) {
  const result = buildParamsSchema(schema).safeParse(params);
  if (result.success) return;
  for (const issue of result.error.issues) ctx.addIssue({ code: "custom", message: issue.message, path: [path, ...issue.path] });
}
