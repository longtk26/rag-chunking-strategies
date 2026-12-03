import { apiClient } from "@/lib/api-client";
import type { TPreviewRequest, TPreviewResponse, TRetriever, TStrategy } from "@/types/api";

export const fetchStrategies = () => apiClient.get<TStrategy[]>("/chunking/strategies");
export const fetchRetrievers = () => apiClient.get<TRetriever[]>("/retrieval/retrievers");
export const previewChunks = (body: TPreviewRequest) => apiClient.post<TPreviewResponse>("/chunking/preview", body);
