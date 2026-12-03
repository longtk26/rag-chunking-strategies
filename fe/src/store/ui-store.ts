import { create } from "zustand";
import { devtools, persist } from "zustand/middleware";
import type { TMetricName } from "@/types/api";

type TUiState = {
  /** Metric the leaderboard heatmap colours by (remembered across visits). */
  leaderboardMetric: Exclude<TMetricName, "hit">;
  /** Up to two run ids picked in the runs table for the Compare page. */
  compareIds: number[];
  setLeaderboardMetric: (metric: TUiState["leaderboardMetric"]) => void;
  toggleCompare: (id: number) => void;
  clearCompare: () => void;
};

export const useUiStore = create<TUiState>()(
  devtools(
    persist(
      (set) => ({
        leaderboardMetric: "recall",
        compareIds: [],
        setLeaderboardMetric: (leaderboardMetric) => set({ leaderboardMetric }, false, "setLeaderboardMetric"),
        toggleCompare: (id) =>
          set(
            (s) => ({
              compareIds: s.compareIds.includes(id)
                ? s.compareIds.filter((x) => x !== id)
                : [...s.compareIds, id].slice(-2), // keep the last two picked
            }),
            false,
            "toggleCompare",
          ),
        clearCompare: () => set({ compareIds: [] }, false, "clearCompare"),
      }),
      { name: "rag-eval-ui", partialize: (s) => ({ leaderboardMetric: s.leaderboardMetric }) },
    ),
    { name: "ui-store" },
  ),
);

// atomic selectors
export const useLeaderboardMetric = () => useUiStore((s) => s.leaderboardMetric);
export const useSetLeaderboardMetric = () => useUiStore((s) => s.setLeaderboardMetric);
export const useCompareIds = () => useUiStore((s) => s.compareIds);
export const useToggleCompare = () => useUiStore((s) => s.toggleCompare);
export const useClearCompare = () => useUiStore((s) => s.clearCompare);
