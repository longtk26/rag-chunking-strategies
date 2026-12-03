// Shapes returned by the FastAPI backend (be/), /api/v1.

export type TPage<T> = { items: T[]; total: number; offset: number; limit: number };

export type TApiErrorBody = { error: { code: string; message: string; details: Record<string, unknown> } };

export type TScope = "corpus" | "document";

export type TDataset = {
  key: string; // "large/01_fixed_size"
  name: string;
  tier: "toy" | "large";
  strategy: string;
  source: string;
  license: string;
  url: string;
  scope: TScope;
  docs: number;
  chars: number;
  questions: number;
  question_types: Record<string, number>;
  notes: string;
};

export type TDocumentSummary = { id: string; title: string; chars: number };
export type TDocument = { id: string; title: string; text: string; meta: Record<string, unknown> };

// ---- strategies ---------------------------------------------------------

export type TJsonSchemaProperty = {
  type?: "integer" | "number" | "string" | "boolean" | "array" | "null";
  title?: string;
  description?: string;
  default?: unknown;
  minimum?: number;
  maximum?: number;
  exclusiveMinimum?: number;
  exclusiveMaximum?: number;
  enum?: (string | number)[];
  items?: TJsonSchemaProperty;
  anyOf?: TJsonSchemaProperty[];
};

export type TParamsSchema = {
  title?: string;
  type: "object";
  properties: Record<string, TJsonSchemaProperty>;
  required?: string[];
};

export type TStrategy = {
  name: string;
  title: string;
  summary: string;
  target_dataset: string;
  implemented: boolean;
  rewrites_text: boolean;
  params_schema: TParamsSchema;
  defaults: Record<string, unknown>;
};

export type TRetriever = { name: string; title: string; summary: string };

export type TChunk = {
  index: number;
  start: number;
  end: number;
  context_start: number;
  context_end: number;
  text: string;
  meta: Record<string, unknown>;
};

export type TPreviewRequest = {
  strategy: string;
  params: Record<string, unknown>;
  dataset?: string;
  doc_id?: string;
  text?: string;
  title?: string;
};

export type TPreviewResponse = {
  strategy: string;
  params: Record<string, unknown>;
  doc_id: string;
  title: string;
  text: string;
  chunks: TChunk[];
  stats: { count: number; mean_chars: number; min_chars: number; max_chars: number; coverage: number };
  problems: string[];
  elapsed_ms: number;
};

// ---- evaluations --------------------------------------------------------

export type TMetricName = "recall" | "precision" | "iou" | "hit" | "complete" | "mrr";
export type TInterval = [number, number];

export type TMetricBlock = { n: number; retrieved_chars: number } & Record<TMetricName, number>;
export type TOverallMetrics = TMetricBlock & Partial<Record<`${TMetricName}_ci`, TInterval>>;

export type TRunMetrics = {
  scope: TScope;
  k: number;
  overall: TOverallMetrics;
  by_type: Record<string, TMetricBlock>;
  counts: { questions: number; answerable: number; unanswerable: number; docs_indexed: number };
  chunks: {
    count: number;
    per_doc: number;
    text_chars_mean: number;
    text_chars_p50: number;
    text_chars_p95: number;
    text_chars_max: number;
    returned_chars_mean: number;
  };
  timings: { chunk_s: number; index_s: number; search_s: number; search_ms_per_query: number };
};

export type TRunStatus = "pending" | "running" | "completed" | "failed";

export type TEvalRun = {
  id: number;
  dataset: string;
  strategy: string;
  strategy_params: Record<string, unknown>;
  retriever: string;
  k: number;
  max_questions: number | null;
  seed: number;
  label: string;
  status: TRunStatus;
  progress: number;
  error: string | null;
  metrics: TRunMetrics | Record<string, never>;
  created_at: string | null;
  finished_at: string | null;
};

export type TCreateRunRequest = {
  dataset: string;
  strategy: string;
  strategy_params: Record<string, unknown>;
  retriever: string;
  k: number;
  max_questions: number | null;
  seed: number;
  label: string;
};

export type TEvidenceSpan = { doc: string; start: number; end: number; text: string };
export type TRetrievedChunk = {
  rank: number;
  score: number;
  doc_id: string;
  chunk_index: number;
  start: number; // the returned span: what the LLM would read
  end: number;
};

export type TQuestionResult = {
  question_id: string;
  question: string;
  answer: string;
  type: string;
  recall: number | null;
  precision: number | null;
  iou: number | null;
  hit: boolean | null;
  complete: boolean | null;
  reciprocal_rank: number | null;
  retrieved_chars: number;
  evidence: TEvidenceSpan[];
  retrieved: TRetrievedChunk[];
};

export type TOutcome = "hit" | "miss" | "partial" | "complete" | "unanswerable";
export type TQuestionSort = "recall_asc" | "recall_desc" | "rank_asc" | "id";

export type TQuestionDetail = {
  run: TEvalRun;
  result: TQuestionResult;
  documents: { id: string; title: string; text: string }[];
};

export type TLeaderboardCell = {
  dataset: string;
  strategy: string;
  run_id: number;
  retriever: string;
  k: number;
  recall: number;
  precision: number;
  iou: number;
  mrr: number;
  complete: number;
  questions: number;
};

export type TPairedMetric = {
  n: number;
  mean_diff: number;
  ci: TInterval;
  p_better: number;
  wins: number;
  losses: number;
  ties: number;
};

export type TCompareResponse = {
  runs: [TEvalRun, TEvalRun];
  common_questions: number;
  metrics: Record<string, TPairedMetric>;
  questions: { question_id: string; type: string; question: string; recall: [number, number] }[];
};
