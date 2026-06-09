import apiClient from "./client";
import type { Experiment, EvaluationRun, EvaluationResult, LeaderboardEntry } from "@/types";

export const experimentsApi = {
  list: () => apiClient.get<Experiment[]>("/experiments").then((r) => r.data),
  get: (id: string) => apiClient.get<Experiment>(`/experiments/${id}`).then((r) => r.data),
  create: (payload: { name: string; description?: string; tags?: string[] }) =>
    apiClient.post<Experiment>("/experiments", payload).then((r) => r.data),
  delete: (id: string) => apiClient.delete(`/experiments/${id}`),

  listRuns: (experimentId: string) =>
    apiClient.get<EvaluationRun[]>(`/experiments/${experimentId}/runs`).then((r) => r.data),

  getRun: (experimentId: string, runId: string) =>
    apiClient.get<EvaluationRun>(`/experiments/${experimentId}/runs/${runId}`).then((r) => r.data),

  createRun: (
    experimentId: string,
    payload: {
      name: string;
      provider: string;
      model: string;
      evaluators: string[];
      items?: object[];
      dataset_id?: string;
      dataset_version_id?: string;
      config?: object;
    }
  ) =>
    apiClient.post<EvaluationRun>(`/experiments/${experimentId}/runs`, payload).then((r) => r.data),

  listResults: (experimentId: string, runId: string, skip = 0, limit = 100) =>
    apiClient
      .get<EvaluationResult[]>(`/experiments/${experimentId}/runs/${runId}/results`, {
        params: { skip, limit },
      })
      .then((r) => r.data),

  leaderboard: (experimentId: string) =>
    apiClient.get<LeaderboardEntry[]>(`/experiments/${experimentId}/leaderboard`).then((r) => r.data),
};
