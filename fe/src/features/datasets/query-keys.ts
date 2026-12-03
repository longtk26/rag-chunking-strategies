export const datasetKeys = {
  all: ["datasets"] as const,
  list: () => [...datasetKeys.all, "list"] as const,
  documents: (datasetKey: string, q: string) => [...datasetKeys.all, datasetKey, "documents", q] as const,
  document: (datasetKey: string, docId: string) => [...datasetKeys.all, datasetKey, "document", docId] as const,
};
