import { useEffect, useMemo, useRef } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useForm, useWatch } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import { useDatasets } from "@/features/datasets/hooks/use-datasets";
import { useRetrievers, useStrategies } from "@/features/strategies/hooks/use-strategies";
import { fromFormParams, refineParams, toFormParams } from "@/features/strategies/schemas/params-schema";
import { ApiError } from "@/lib/api-client";
import { paramsLabel } from "@/lib/format";
import { newRunSchema, type TNewRunFormValues } from "../schemas/new-run-schema";
import { useCreateRun, useRun } from "./use-runs";

const DEFAULTS: TNewRunFormValues = {
  dataset: "large/01_fixed_size",
  strategy: "fixed_size",
  strategy_params: {},
  retriever: "bm25",
  k: 5,
  all_questions: false,
  max_questions: 300,
  seed: 13,
  label: "",
};

/** New-run form: prefilled from ?dataset=&strategy=&k=… or ?from=<runId>, params form generated per strategy. */
export function useNewRunForm() {
  const params = useSearchParams();
  const router = useRouter();
  const strategies = useStrategies();
  const datasets = useDatasets();
  const retrievers = useRetrievers();
  const fromId = Number(params.get("from") ?? Number.NaN);
  const fromRun = useRun(fromId);
  const create = useCreateRun();

  const strategyMap = useMemo(() => new Map((strategies.data ?? []).map((s) => [s.name, s])), [strategies.data]);

  const schema = useMemo(
    () =>
      newRunSchema.superRefine((v, ctx) => {
        const s = strategyMap.get(v.strategy);
        if (s && !s.implemented) ctx.addIssue({ code: "custom", path: ["strategy"], message: "Not implemented yet: its chunk() raises NotImplementedError" });
        refineParams(s?.params_schema, v.strategy_params, ctx, "strategy_params");
      }),
    [strategyMap],
  );

  const form = useForm<TNewRunFormValues>({ resolver: zodResolver(schema), defaultValues: DEFAULTS, mode: "onChange" });

  // fill the form once, when strategies (and the run to copy) are known
  const initialised = useRef(false);
  useEffect(() => {
    if (initialised.current || !strategies.data || (Number.isFinite(fromId) && fromRun.isLoading)) return;
    initialised.current = true;
    const src = fromRun.data;
    const strategy = src?.strategy ?? params.get("strategy") ?? DEFAULTS.strategy;
    const n = src ? src.max_questions : params.has("n") ? (params.get("n") ? Number(params.get("n")) : null) : DEFAULTS.max_questions;
    form.reset({
      dataset: src?.dataset ?? params.get("dataset") ?? DEFAULTS.dataset,
      strategy,
      strategy_params: toFormParams(strategyMap.get(strategy)?.params_schema, src?.strategy_params ?? strategyMap.get(strategy)?.defaults ?? {}),
      retriever: src?.retriever ?? params.get("retriever") ?? DEFAULTS.retriever,
      k: src?.k ?? Number(params.get("k") ?? DEFAULTS.k),
      all_questions: n === null,
      max_questions: n ?? DEFAULTS.max_questions,
      seed: src?.seed ?? Number(params.get("seed") ?? DEFAULTS.seed),
      label: params.get("label") ?? "",
    });
  }, [strategies.data, fromRun.data, fromRun.isLoading, fromId, params, form, strategyMap]);

  const watched = useWatch({ control: form.control });
  const strategy = strategyMap.get(watched.strategy ?? "");
  const dataset = datasets.data?.find((d) => d.key === watched.dataset);

  /** switching strategy loads its defaults */
  const changeStrategy = (name: string) => {
    form.setValue("strategy", name, { shouldValidate: true });
    const s = strategyMap.get(name);
    form.setValue("strategy_params", toFormParams(s?.params_schema, s?.defaults ?? {}), { shouldValidate: true });
  };

  const onSubmit = form.handleSubmit((v) => {
    const s = strategyMap.get(v.strategy);
    create.mutate(
      {
        dataset: v.dataset,
        strategy: v.strategy,
        strategy_params: fromFormParams(s?.params_schema, v.strategy_params),
        retriever: v.retriever,
        k: v.k,
        max_questions: v.all_questions ? null : v.max_questions,
        seed: v.seed,
        label: v.label,
      },
      {
        onSuccess: (run) => {
          toast.success(`Run #${run.id} started`);
          router.push(`/runs/${run.id}`);
        },
        onError: (e) => {
          // map pydantic errors from 400 INVALID_STRATEGY_PARAMS onto the fields
          const errors = e instanceof ApiError ? (e.details.errors as { loc?: (string | number)[]; msg: string }[] | undefined) : undefined;
          if (errors?.length) {
            for (const err of errors) {
              const field = err.loc?.filter((x) => typeof x === "string").at(-1);
              form.setError(field && s?.params_schema.properties[field] ? `strategy_params.${field}` : "strategy_params", { message: err.msg.replace(/^Value error, /, "") });
            }
            toast.error("The server rejected the strategy params");
          } else toast.error(e.message);
        },
      },
    );
  });

  // the same run from the terminal, so the UI teaches the CLI too
  const cli = useMemo(() => {
    const p = paramsLabel(fromFormParams(strategy?.params_schema, (watched.strategy_params ?? {}) as Record<string, string | number | boolean>));
    const parts = [`make eval D=${watched.dataset} S=${watched.strategy}`];
    if (p) parts.push(`P='${p}'`);
    if (watched.retriever !== "bm25") parts.push(`R=${watched.retriever}`);
    if (watched.k !== 5) parts.push(`K=${watched.k}`);
    if (!watched.all_questions && watched.max_questions !== 300) parts.push(`N=${watched.max_questions}`);
    return parts.join(" ");
  }, [watched, strategy]);

  return {
    form,
    onSubmit,
    changeStrategy,
    submitting: create.isPending,
    strategies: strategies.data ?? [],
    datasets: datasets.data ?? [],
    retrievers: retrievers.data ?? [],
    strategy,
    dataset,
    fromRun: fromRun.data,
    cli,
    loading: strategies.isLoading || datasets.isLoading,
    error: strategies.error ?? datasets.error,
  };
}
