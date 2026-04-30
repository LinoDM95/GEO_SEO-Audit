import { apiFetch } from "@/lib/apiClient";
import type { FreeReportResponse } from "../types";

export const getFreeReport = (
  scanId: string,
  signal?: AbortSignal,
): Promise<FreeReportResponse> =>
  apiFetch<FreeReportResponse>(`/reports/${scanId}/free/`, { signal });
