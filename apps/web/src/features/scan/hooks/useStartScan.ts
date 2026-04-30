import { useMutation } from "@tanstack/react-query";

import { createScan } from "../api/scanApi";

export const useStartScan = () => useMutation({ mutationFn: createScan });
