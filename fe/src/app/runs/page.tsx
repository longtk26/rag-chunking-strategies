import type { Metadata } from "next";
import Link from "next/link";
import { FlaskConical } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Container } from "@/components/layout/container";
import { PageHeader } from "@/components/layout/page-header";
import { RunsView } from "@/features/evaluations/components/runs-view";

export const metadata: Metadata = { title: "Runs" };

export default function RunsPage() {
  return (
    <Container className="pb-12">
      <PageHeader
        crumbs={[{ label: "Runs" }]}
        title="Runs"
        description="Every evaluation run, newest first. Running runs update live."
        actions={
          <Button nativeButton={false} render={<Link href="/runs/new" />}>
            <FlaskConical /> New run
          </Button>
        }
      />
      <div className="mt-4">
        <RunsView />
      </div>
    </Container>
  );
}
