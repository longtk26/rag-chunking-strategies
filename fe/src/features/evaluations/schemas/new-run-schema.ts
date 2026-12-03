import { z } from "zod";

export const newRunSchema = z.object({
  dataset: z.string().min(1, "Pick a dataset"),
  strategy: z.string().min(1, "Pick a strategy"),
  strategy_params: z.record(z.string(), z.union([z.string(), z.number(), z.boolean()])),
  retriever: z.string().min(1),
  k: z.number({ error: "Enter a number" }).int().min(1, "At least 1").max(50, "At most 50"),
  all_questions: z.boolean(),
  max_questions: z.number({ error: "Enter a number" }).int().min(1, "At least 1").max(100_000),
  seed: z.number({ error: "Enter a number" }).int(),
  label: z.string().max(200),
});

export type TNewRunFormValues = z.infer<typeof newRunSchema>;
