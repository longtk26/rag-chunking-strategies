import type { Metadata } from "next";
import { Suspense } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { Container } from "@/components/layout/container";
import { PageHeader } from "@/components/layout/page-header";
import { CompareView } from "@/features/evaluations/components/compare-view";

export const metadata: Metadata = { title: "Compare" };

export default function ComparePage() {
  return (
    <Container className="pb-12">
      <PageHeader
        crumbs={[{ label: "Compare" }]}
        title="Is the difference real?"
        description="Two runs on the same questions, compared question by question. Confidence intervals of two separate runs often overlap even when one is clearly better; pairing removes most of that noise."
      />
      <div className="mt-4">
        <Suspense fallback={<Skeleton className="h-96" />}>
          <CompareView />
        </Suspense>
      </div>
    </Container>
  );
}
