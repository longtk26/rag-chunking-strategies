import { Suspense } from "react";
import { PageSkeleton } from "@/components/shared/page-skeleton";
import { RunDetailView } from "@/features/evaluations/components/run-detail-view";

export default function RunPage() {
  return (
    <Suspense fallback={<PageSkeleton />}>
      <RunDetailView />
    </Suspense>
  );
}
