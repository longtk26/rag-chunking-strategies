import { Skeleton } from "@/components/ui/skeleton";
import { Container } from "@/components/layout/container";

export function PageSkeleton() {
  return (
    <Container className="flex flex-col gap-6 pt-4 pb-12">
      <Skeleton className="h-5 w-48" />
      <Skeleton className="h-8 w-96" />
      <Skeleton className="h-28 w-full" />
      <Skeleton className="h-80 w-full" />
    </Container>
  );
}
