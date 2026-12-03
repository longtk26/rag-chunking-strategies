"use client";

import { Trash2 } from "lucide-react";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { useDeleteRun } from "../hooks/use-runs";

type DeleteRunButtonProps = { runId: number; onDeleted?: () => void; withLabel?: boolean };

export function DeleteRunButton({ runId, onDeleted, withLabel = false }: DeleteRunButtonProps) {
  const del = useDeleteRun();
  return (
    <AlertDialog>
      <AlertDialogTrigger
        render={
          <Button variant={withLabel ? "outline" : "ghost"} size={withLabel ? "default" : "icon-sm"} aria-label={`Delete run ${runId}`} />
        }
      >
        <Trash2 />
        {withLabel && "Delete"}
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete run #{runId}?</AlertDialogTitle>
          <AlertDialogDescription>Its metrics and per-question results are removed. You can re-run the same config later.</AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          <AlertDialogAction variant="destructive" onClick={() => del.mutate(runId, { onSuccess: onDeleted })}>
            Delete
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
