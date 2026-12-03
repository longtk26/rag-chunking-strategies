import { z } from "zod";

export const previewSchema = z
  .object({
    source: z.enum(["dataset", "text"]),
    dataset: z.string(),
    doc_id: z.string(),
    text: z.string().max(500_000, "At most 500,000 characters"),
    strategy: z.string().min(1, "Pick a strategy"),
    strategy_params: z.record(z.string(), z.union([z.string(), z.number(), z.boolean()])),
  })
  .superRefine((v, ctx) => {
    if (v.source === "dataset" && !v.doc_id) ctx.addIssue({ code: "custom", path: ["doc_id"], message: "Pick a document" });
    if (v.source === "text" && !v.text.trim()) ctx.addIssue({ code: "custom", path: ["text"], message: "Paste some text" });
  });

export type TPreviewFormValues = z.infer<typeof previewSchema>;
