"use client";

import type { ChangeEvent } from "react";
import { Controller, FormProvider } from "react-hook-form";
import { Crosshair, Info, Play, TriangleAlert } from "lucide-react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";
import { Switch } from "@/components/ui/switch";
import { ErrorState } from "@/components/shared/error-state";
import { OptionSelect } from "@/components/shared/option-select";
import { ParamsFields } from "@/features/strategies/components/params-fields";
import { useNewRunForm } from "../hooks/use-new-run-form";

const numberInput = (field: { value: number; onChange: (v: number) => void }) => ({
  value: Number.isNaN(field.value) ? "" : String(field.value),
  onChange: (e: ChangeEvent<HTMLInputElement>) => field.onChange(e.target.value === "" ? Number.NaN : e.target.valueAsNumber),
});

export function NewRunForm() {
  const f = useNewRunForm();
  const { control } = f.form;

  if (f.error) return <ErrorState error={f.error} />;
  if (f.loading) return <Skeleton className="h-[640px]" />;

  const scopeDoc = f.dataset?.scope === "document";
  return (
    <FormProvider {...f.form}>
      <form onSubmit={f.onSubmit} className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_22rem]" noValidate>
        <div className="flex flex-col gap-6">
          <Card>
            <CardHeader>
              <CardTitle>1. What to chunk</CardTitle>
              <CardDescription>Each dataset was built to stress one strategy. Start a strategy on its target dataset.</CardDescription>
            </CardHeader>
            <CardContent>
              <FieldGroup className="grid gap-4 sm:grid-cols-2">
                <Controller
                  name="dataset"
                  control={control}
                  render={({ field, fieldState }) => (
                    <Field data-invalid={fieldState.invalid}>
                      <FieldLabel htmlFor="dataset">Dataset</FieldLabel>
                      <OptionSelect
                        id="dataset"
                        value={field.value}
                        onChange={field.onChange}
                        options={f.datasets.map((d) => ({ value: d.key, label: d.key, hint: `${d.scope} · ${d.questions} q` }))}
                      />
                      <FieldDescription>{f.dataset?.source}</FieldDescription>
                      <FieldError errors={[fieldState.error]} />
                    </Field>
                  )}
                />
                <Controller
                  name="strategy"
                  control={control}
                  render={({ field, fieldState }) => (
                    <Field data-invalid={fieldState.invalid}>
                      <FieldLabel htmlFor="strategy">Strategy</FieldLabel>
                      <OptionSelect
                        id="strategy"
                        value={field.value}
                        onChange={f.changeStrategy}
                        options={f.strategies.map((s) => ({ value: s.name, label: s.title, disabled: !s.implemented, hint: s.implemented ? undefined : "to build" }))}
                      />
                      <FieldDescription>{f.strategy?.summary}</FieldDescription>
                      <FieldError errors={[fieldState.error]} />
                    </Field>
                  )}
                />
              </FieldGroup>
              {f.strategy?.target_dataset && f.dataset && f.strategy.target_dataset !== f.dataset.name && (
                <Alert className="mt-4">
                  <Crosshair />
                  <AlertDescription>
                    {f.strategy.title} was built for <b>{f.strategy.target_dataset}</b>. Running it elsewhere is fine too: it shows whether it generalises.
                  </AlertDescription>
                </Alert>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>2. Strategy settings</CardTitle>
              <CardDescription>Generated from the strategy&apos;s Params model. Change one thing at a time between runs.</CardDescription>
            </CardHeader>
            <CardContent>
              <ParamsFields schema={f.strategy?.params_schema} />
              <FieldError className="mt-2" errors={[f.form.formState.errors.strategy_params?.root ?? (f.form.formState.errors.strategy_params as { message?: string } | undefined)]} />
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>3. Retrieval and questions</CardTitle>
              <CardDescription>Keep these equal across runs you want to compare: they decide which questions are asked and how many chunks come back.</CardDescription>
            </CardHeader>
            <CardContent>
              <FieldGroup className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <Controller
                  name="retriever"
                  control={control}
                  render={({ field }) => (
                    <Field>
                      <FieldLabel htmlFor="retriever">Retriever</FieldLabel>
                      <OptionSelect id="retriever" value={field.value} onChange={field.onChange} options={f.retrievers.map((r) => ({ value: r.name, label: r.title }))} />
                    </Field>
                  )}
                />
                <Controller
                  name="k"
                  control={control}
                  render={({ field, fieldState }) => (
                    <Field data-invalid={fieldState.invalid}>
                      <FieldLabel htmlFor="k">k (chunks returned)</FieldLabel>
                      <Input id="k" type="number" min={1} max={50} className="tabular" {...numberInput(field)} aria-invalid={fieldState.invalid} />
                      <FieldError errors={[fieldState.error]} />
                    </Field>
                  )}
                />
                <Controller
                  name="max_questions"
                  control={control}
                  render={({ field, fieldState }) => (
                    <Field data-invalid={fieldState.invalid}>
                      <FieldLabel htmlFor="n">Questions (sampled)</FieldLabel>
                      <Input id="n" type="number" min={1} className="tabular" disabled={f.form.watch("all_questions")} {...numberInput(field)} aria-invalid={fieldState.invalid} />
                      <Controller
                        name="all_questions"
                        control={control}
                        render={({ field: all }) => (
                          <label className="flex items-center gap-2 text-xs text-muted-foreground">
                            <Switch size="sm" checked={all.value} onCheckedChange={all.onChange} /> all {f.dataset?.questions.toLocaleString("en-US")}
                          </label>
                        )}
                      />
                      <FieldError errors={[fieldState.error]} />
                    </Field>
                  )}
                />
                <Controller
                  name="seed"
                  control={control}
                  render={({ field, fieldState }) => (
                    <Field data-invalid={fieldState.invalid}>
                      <FieldLabel htmlFor="seed">Seed</FieldLabel>
                      <Input id="seed" type="number" className="tabular" {...numberInput(field)} aria-invalid={fieldState.invalid} />
                      <FieldDescription>Same seed + count = same questions.</FieldDescription>
                    </Field>
                  )}
                />
              </FieldGroup>
              {scopeDoc && (
                <Alert className="mt-4">
                  <TriangleAlert />
                  <AlertDescription>
                    {f.dataset?.name} uses <b>document scope</b>: each question searches only its own document. Keep k well below the chunks per document, or recall
                    saturates (see the run&apos;s health checks).
                  </AlertDescription>
                </Alert>
              )}
            </CardContent>
          </Card>
        </div>

        <Card className="lg:sticky lg:top-4">
          <CardHeader>
            <CardTitle>Start the run</CardTitle>
            <CardDescription>It runs in the background on the API. The run page updates live.</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            <Controller
              name="label"
              control={control}
              render={({ field }) => (
                <Field>
                  <FieldLabel htmlFor="label">Label (optional)</FieldLabel>
                  <Input id="label" placeholder="e.g. baseline, overlap test" {...field} />
                </Field>
              )}
            />
            {f.fromRun && (
              <p className="flex items-start gap-2 text-xs text-muted-foreground">
                <Info className="mt-0.5 size-3.5 shrink-0" /> Copied from run #{f.fromRun.id}. Change one setting to test its effect.
              </p>
            )}
            <div>
              <div className="mb-1 text-xs font-medium text-muted-foreground">Same run from the terminal (in be/)</div>
              <code className="block rounded-md bg-muted p-3 font-mono text-xs break-all">{f.cli}</code>
            </div>
          </CardContent>
          <CardFooter>
            <Button type="submit" className="w-full" disabled={f.submitting || !f.strategy?.implemented}>
              {f.submitting ? <Spinner /> : <Play />}
              Start run
            </Button>
          </CardFooter>
        </Card>
      </form>
    </FormProvider>
  );
}
