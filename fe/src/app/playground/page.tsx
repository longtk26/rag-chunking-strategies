import type { Metadata } from "next";
import { Container } from "@/components/layout/container";
import { PageHeader } from "@/components/layout/page-header";
import { PlaygroundView } from "@/features/playground/components/playground-view";

export const metadata: Metadata = { title: "Chunk playground" };

export default function PlaygroundPage() {
  return (
    <Container className="pb-12">
      <PageHeader
        crumbs={[{ label: "Chunk playground" }]}
        title="Chunk playground"
        description="POST /chunking/preview: run one strategy on one document and look at the result before spending an evaluation run on it."
      />
      <div className="mt-4">
        <PlaygroundView />
      </div>
    </Container>
  );
}
