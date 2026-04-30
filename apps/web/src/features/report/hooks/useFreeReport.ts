import { useQuery } from "@tanstack/react-query";

import { getFreeReport } from "../api/reportApi";
import { isReportReady, type FreeReportResponse } from "../types";

export const useFreeReport = (scanId: string | undefined) =>
  useQuery<FreeReportResponse>({
    queryKey: ["report", "free", scanId],
    queryFn: ({ signal }) => getFreeReport(scanId!, signal),
    enabled: Boolean(scanId),
    refetchInterval: (query) => {
      const data = query.state.data;
      if (!data) return 2000;
      if (!isReportReady(data)) return 2000;
      return false;
    },
  });
