import type { Metadata } from "next";
import { Suspense } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { Container } from "@/components/layout/container";
import { PageHeader } from "@/components/layout/page-header";
import { NewRunForm } from "@/features/evaluations/components/new-run-form";

export const metadata: Metadata = { title: "New run" };

export default function NewRunPage() {
  return (
    <Container className="pb-12">
      <PageHeader
        crumbs={[{ label: "Runs", href: "/runs" }, { label: "New run" }]}
        title="New evaluation run"
        description="Chunk a dataset with one strategy, retrieve the top-k chunks for each question, and score them against the gold evidence spans."
      />
      <div className="mt-4">
        <Suspense fallback={<Skeleton className="h-[640px]" />}>
          <NewRunForm />
        </Suspense>
      </div>
    </Container>
  );
}
