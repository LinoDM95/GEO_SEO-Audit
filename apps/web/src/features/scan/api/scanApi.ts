import { apiFetch } from "@/lib/apiClient";
import type { Scan, ScanCreateInput } from "../types";

export const createScan = (input: ScanCreateInput): Promise<Scan> =>
  apiFetch<Scan>("/scans/", { method: "POST", body: input });

export const getScan = (id: string, signal?: AbortSignal): Promise<Scan> =>
  apiFetch<Scan>(`/scans/${id}/`, { signal });
