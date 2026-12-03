import type { Metadata } from "next";
import { Container } from "@/components/layout/container";
import { PageHeader } from "@/components/layout/page-header";
import { DatasetsTable } from "@/features/datasets/components/datasets-table";

export const metadata: Metadata = { title: "Datasets" };

export default function DatasetsPage() {
  return (
    <Container className="pb-12">
      <PageHeader
        crumbs={[{ label: "Datasets" }]}
        title="Datasets"
        description="One dataset per chunking strategy, each chosen to stress it. Gold evidence is a list of character spans in the documents, so any chunking can be scored. Rebuild them with make data in the repo root."
      />
      <div className="mt-4">
        <DatasetsTable />
      </div>
    </Container>
  );
}
