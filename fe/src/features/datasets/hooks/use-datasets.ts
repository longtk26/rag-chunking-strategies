import { useQuery } from "@tanstack/react-query";
import { fetchDatasets, fetchDocument, fetchDocuments } from "../api/datasets-api";
import { datasetKeys } from "../query-keys";

export function useDatasets() {
  return useQuery({ queryKey: datasetKeys.list(), queryFn: fetchDatasets, staleTime: Infinity });
}

export function useDatasetMap() {
  const query = useDatasets();
  const map = new Map((query.data ?? []).map((d) => [d.key, d]));
  return { ...query, map };
}

export function useDocuments(datasetKey: string | undefined, q: string) {
  return useQuery({
    queryKey: datasetKeys.documents(datasetKey ?? "", q),
    queryFn: () => fetchDocuments(datasetKey!, q),
    enabled: !!datasetKey,
    staleTime: Infinity,
  });
}

export function useDocument(datasetKey: string | undefined, docId: string | undefined) {
  return useQuery({
    queryKey: datasetKeys.document(datasetKey ?? "", docId ?? ""),
    queryFn: () => fetchDocument(datasetKey!, docId!),
    enabled: !!datasetKey && !!docId,
    staleTime: Infinity,
  });
}
