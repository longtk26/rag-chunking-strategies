import { useEffect, useMemo, useRef, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { useForm, useWatch } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useDatasets, useDocuments } from "@/features/datasets/hooks/use-datasets";
import { previewChunks } from "@/features/strategies/api/strategies-api";
import { useStrategies } from "@/features/strategies/hooks/use-strategies";
import { fromFormParams, refineParams, toFormParams } from "@/features/strategies/schemas/params-schema";
import { ApiError } from "@/lib/api-client";
import type { TPreviewRequest } from "@/types/api";
import { previewSchema, type TPreviewFormValues } from "../schemas/preview-schema";

const SAMPLE_TEXT = `# Refund policy

Customers may return any item within 30 days. The item must be unused. Dr. Smith approved this policy in 2024.

## Exceptions

Gift cards cannot be refunded. Sale items can be exchanged but not refunded.

| Item | Window |
|---|---|
| Electronics | 14 days |
| Clothing | 30 days |
`;

/** Chunk one document with any strategy and show where the cuts fall. */
export function usePlayground() {
  const strategies = useStrategies();
  const datasets = useDatasets();
  const [docQuery, setDocQuery] = useState("");
  const strategyMap = useMemo(() => new Map((strategies.data ?? []).map((s) => [s.name, s])), [strategies.data]);

  const schema = useMemo(
    () => previewSchema.superRefine((v, ctx) => refineParams(strategyMap.get(v.strategy)?.params_schema, v.strategy_params, ctx, "strategy_params")),
    [strategyMap],
  );
  const form = useForm<TPreviewFormValues>({
    resolver: zodResolver(schema),
    defaultValues: { source: "dataset", dataset: "toy/01_fixed_size", doc_id: "", text: SAMPLE_TEXT, strategy: "fixed_size", strategy_params: {} },
  });
  const v = useWatch({ control: form.control });
  const documents = useDocuments(v.source === "dataset" ? v.dataset : undefined, docQuery);

  const preview = useMutation({ mutationFn: (body: TPreviewRequest) => previewChunks(body) });

  // load the default strategy's params once strategies arrive
  const ready = useRef(false);
  useEffect(() => {
    if (ready.current || !strategies.data) return;
    ready.current = true;
    const s = strategyMap.get("fixed_size");
    form.setValue("strategy_params", toFormParams(s?.params_schema, s?.defaults ?? {}));
  }, [strategies.data, strategyMap, form]);

  // pick the first document of the dataset when the list changes and nothing valid is selected
  useEffect(() => {
    const items = documents.data?.items ?? [];
    if (items.length && !items.some((d) => d.id === form.getValues("doc_id"))) form.setValue("doc_id", items[0].id);
  }, [documents.data, form]);

  const changeStrategy = (name: string) => {
    const s = strategyMap.get(name);
    form.setValue("strategy", name);
    form.setValue("strategy_params", toFormParams(s?.params_schema, s?.defaults ?? {}), { shouldValidate: true });
  };

  const onSubmit = form.handleSubmit((values) => {
    const s = strategyMap.get(values.strategy);
    const params = fromFormParams(s?.params_schema, values.strategy_params);
    preview.mutate(
      values.source === "dataset"
        ? { strategy: values.strategy, params, dataset: values.dataset, doc_id: values.doc_id }
        : { strategy: values.strategy, params, text: values.text, title: "Pasted text" },
      {
        onError: (e) => {
          const errors = e instanceof ApiError ? (e.details.errors as { loc?: (string | number)[]; msg: string }[] | undefined) : undefined;
          for (const err of errors ?? []) {
            const field = err.loc?.filter((x) => typeof x === "string").at(-1);
            if (field && s?.params_schema.properties[field]) form.setError(`strategy_params.${field}`, { message: err.msg.replace(/^Value error, /, "") });
          }
        },
      },
    );
  });

  return {
    form,
    onSubmit,
    changeStrategy,
    docQuery,
    setDocQuery,
    strategies: strategies.data ?? [],
    strategy: strategyMap.get(v.strategy ?? ""),
    datasets: datasets.data ?? [],
    documents: documents.data?.items ?? [],
    documentsTotal: documents.data?.total ?? 0,
    source: v.source,
    preview,
  };
}
