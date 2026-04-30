import { useQuery } from "@tanstack/react-query";

import { getScan } from "../api/scanApi";
import type { Scan } from "../types";

export const useScanStatus = (scanId: string | undefined) =>
  useQuery<Scan>({
    queryKey: ["scan", scanId],
    queryFn: ({ signal }) => getScan(scanId!, signal),
    enabled: Boolean(scanId),
    refetchInterval: (query) => {
      const data = query.state.data;
      if (!data) return 1500;
      if (data.status === "running" || data.status === "pending") return 1500;
      return false;
    },
  });
