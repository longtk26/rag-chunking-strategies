export const strategyKeys = {
  all: ["strategies"] as const,
  list: () => [...strategyKeys.all, "list"] as const,
  retrievers: () => ["retrievers"] as const,
};
