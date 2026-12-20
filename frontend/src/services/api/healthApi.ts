import { apiClient } from "./client";
import type { HealthStatus } from "@/types";

export const healthApi = {
  async get(signal?: AbortSignal) {
    return (await apiClient.get<HealthStatus>("/health", { signal })).data;
  },
};
