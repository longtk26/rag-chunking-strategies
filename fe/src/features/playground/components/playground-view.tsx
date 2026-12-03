"use client";

import { Controller, FormProvider } from "react-hook-form";
import { Scissors } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from "@/components/ui/empty";
import { Field, FieldDescription, FieldError, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";
import { ErrorState } from "@/components/shared/error-state";
import { OptionSelect } from "@/components/shared/option-select";
import { Segmented } from "@/components/shared/segmented";
import { ParamsFields } from "@/features/strategies/components/params-fields";
import { usePlayground } from "../hooks/use-playground";
import { PreviewResult } from "./preview-result";

export function PlaygroundView() {
  const p = usePlayground();
  const { control } = p.form;

  return (
    <div className="grid items-start gap-6 lg:grid-cols-[24rem_minmax(0,1fr)]">
      <FormProvider {...p.form}>
        <form onSubmit={p.onSubmit} noValidate className="lg:sticky lg:top-4">
          <Card>
            <CardHeader>
              <CardTitle>Chunk a document</CardTitle>
              <CardDescription>Implement a strategy in be/, restart the API, then check its cuts here before you evaluate it.</CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col gap-4">
              <Controller
                name="source"
                control={control}
                render={({ field }) => (
                  <Segmented
                    aria-label="Source"
                    value={field.value}
                    onChange={field.onChange}
                    options={[
                      { value: "dataset", label: "Dataset document" },
                      { value: "text", label: "Paste text" },
                    ]}
                  />
                )}
              />
              {p.source === "dataset" ? (
                <>
                  <Controller
                    name="dataset"
                    control={control}
                    render={({ field }) => (
                      <Field>
                        <FieldLabel htmlFor="pg-dataset">Dataset</FieldLabel>
                        <OptionSelect id="pg-dataset" value={field.value} onChange={field.onChange} options={p.datasets.map((d) => ({ value: d.key, label: d.key }))} />
                      </Field>
                    )}
                  />
                  <Controller
                    name="doc_id"
                    control={control}
                    render={({ field, fieldState }) => (
                      <Field data-invalid={fieldState.invalid}>
                        <FieldLabel htmlFor="pg-doc">Document</FieldLabel>
                        <Input placeholder="Search titles…" value={p.docQuery} onChange={(e) => p.setDocQuery(e.target.value)} aria-label="Search documents" />
                        <OptionSelect
                          id="pg-doc"
                          className="w-full"
                          value={field.value || undefined}
                          onChange={field.onChange}
                          placeholder="No match"
                          options={p.documents.map((d) => ({ value: d.id, label: (d.title || d.id).slice(0, 60), hint: `${d.chars.toLocaleString("en-US")} ch` }))}
                        />
                        <FieldDescription>
                          {p.documentsTotal > p.documents.length ? `First ${p.documents.length} of ${p.documentsTotal}; search to narrow.` : `${p.documentsTotal} documents`}
                        </FieldDescription>
                        <FieldError errors={[fieldState.error]} />
                      </Field>
                    )}
                  />
                </>
              ) : (
                <Controller
                  name="text"
                  control={control}
                  render={({ field, fieldState }) => (
                    <Field data-invalid={fieldState.invalid}>
                      <FieldLabel htmlFor="pg-text">Text</FieldLabel>
                      <Textarea id="pg-text" rows={10} className="max-h-80 font-mono text-xs" {...field} aria-invalid={fieldState.invalid} />
                      <FieldError errors={[fieldState.error]} />
                    </Field>
                  )}
                />
              )}

              <Separator />

              <Controller
                name="strategy"
                control={control}
                render={({ field }) => (
                  <Field>
                    <FieldLabel htmlFor="pg-strategy">Strategy</FieldLabel>
                    <OptionSelect
                      id="pg-strategy"
                      value={field.value}
                      onChange={p.changeStrategy}
                      options={p.strategies.map((s) => ({ value: s.name, label: s.title, hint: s.implemented ? undefined : "to build" }))}
                    />
                    <FieldDescription>{p.strategy?.summary}</FieldDescription>
                  </Field>
                )}
              />
              <ParamsFields schema={p.strategy?.params_schema} columns={1} />
              <Button type="submit" disabled={p.preview.isPending}>
                {p.preview.isPending ? <Spinner /> : <Scissors />}
                Preview chunks
              </Button>
            </CardContent>
          </Card>
        </form>
      </FormProvider>

      <div className="min-w-0">
        {p.preview.error ? (
          <ErrorState error={p.preview.error} title="The strategy failed" />
        ) : p.preview.isPending && !p.preview.data ? (
          <Skeleton className="h-[480px]" />
        ) : p.preview.data ? (
          <PreviewResult key={`${p.preview.data.doc_id}-${p.preview.submittedAt}`} result={p.preview.data} />
        ) : (
          <Empty className="min-h-[480px] border">
            <EmptyHeader>
              <EmptyTitle>See where the cuts fall</EmptyTitle>
              <EmptyDescription>
                Pick a document and a strategy, then Preview. You get the boundaries on the text, every chunk, the size distribution, and the contract checks the
                evaluator runs.
              </EmptyDescription>
            </EmptyHeader>
          </Empty>
        )}
      </div>
    </div>
  );
}
