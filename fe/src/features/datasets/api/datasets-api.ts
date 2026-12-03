import { apiClient, seg } from "@/lib/api-client";
import type { TDataset, TDocument, TDocumentSummary, TPage } from "@/types/api";

export const fetchDatasets = () => apiClient.get<TDataset[]>("/datasets");

export const fetchDocuments = (datasetKey: string, q: string, limit = 50) =>
  apiClient.get<TPage<TDocumentSummary>>(`/datasets/${datasetKey}/documents`, { q, limit });

export const fetchDocument = (datasetKey: string, docId: string) =>
  apiClient.get<TDocument>(`/datasets/${datasetKey}/documents/${seg(docId)}`);
