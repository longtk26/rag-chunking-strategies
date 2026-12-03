import { Suspense } from "react";
import { PageSkeleton } from "@/components/shared/page-skeleton";
import { QuestionDetailView } from "@/features/evaluations/components/question-detail-view";

export default function QuestionPage() {
  return (
    <Suspense fallback={<PageSkeleton />}>
      <QuestionDetailView />
    </Suspense>
  );
}
