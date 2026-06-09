import apiClient from "./client";
import type { Dataset, DatasetVersion, DatasetItem } from "@/types";

export const datasetsApi = {
  list: (tag?: string) =>
    apiClient.get<Dataset[]>("/datasets", { params: tag ? { tag } : {} }).then((r) => r.data),

  get: (id: string) =>
    apiClient.get<Dataset>(`/datasets/${id}`).then((r) => r.data),

  create: (payload: { name: string; description?: string; tags?: string[] }) =>
    apiClient.post<Dataset>("/datasets", payload).then((r) => r.data),

  update: (id: string, payload: Partial<Dataset>) =>
    apiClient.patch<Dataset>(`/datasets/${id}`, payload).then((r) => r.data),

  delete: (id: string) =>
    apiClient.delete(`/datasets/${id}`),

  listVersions: (datasetId: string) =>
    apiClient.get<DatasetVersion[]>(`/datasets/${datasetId}/versions`).then((r) => r.data),

  createVersion: (datasetId: string, items: object[], description?: string) =>
    apiClient
      .post<DatasetVersion>(`/datasets/${datasetId}/versions`, { items, version_description: description })
      .then((r) => r.data),

  listItems: (datasetId: string, versionId: string, skip = 0, limit = 100) =>
    apiClient
      .get<DatasetItem[]>(`/datasets/${datasetId}/versions/${versionId}/items`, { params: { skip, limit } })
      .then((r) => r.data),

  importJsonl: (datasetId: string, file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return apiClient
      .post<DatasetVersion>(`/datasets/${datasetId}/import`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data);
  },

  exportJsonl: (datasetId: string, versionId: string) =>
    apiClient
      .get(`/datasets/${datasetId}/versions/${versionId}/export`, { responseType: "blob" })
      .then((r) => r.data),
};
