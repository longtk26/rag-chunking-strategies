import Link from "next/link";
import { FlaskConical } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Container } from "@/components/layout/container";
import { PageHeader } from "@/components/layout/page-header";
import { Stack } from "@/components/layout/stack";
import { LeaderboardMatrix } from "@/features/evaluations/components/leaderboard-matrix";
import { ReadingGuide } from "@/features/evaluations/components/reading-guide";
import { RecentRuns } from "@/features/evaluations/components/recent-runs";

export default function LeaderboardPage() {
  return (
    <Container className="pb-12">
      <Stack gap="lg">
        <PageHeader
          crumbs={[{ label: "Leaderboard" }]}
          title="Leaderboard"
          description="Which chunking strategy retrieves the gold evidence best, on the dataset built to stress it? Each strategy should beat fixed-size on its own target dataset (marked with a crosshair)."
          actions={
            <Button nativeButton={false} render={<Link href="/runs/new" />}>
              <FlaskConical /> New run
            </Button>
          }
        />
        <LeaderboardMatrix />
        <div className="grid gap-6 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
          <RecentRuns />
          <ReadingGuide />
        </div>
      </Stack>
    </Container>
  );
}
