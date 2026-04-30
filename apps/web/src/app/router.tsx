import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { LandingPage } from "@/pages/LandingPage";
import { ScanProgressPage } from "@/pages/ScanProgressPage";
import { FreeReportPage } from "@/pages/FreeReportPage";

export const AppRouter = () => (
  <BrowserRouter>
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/scan/:scanId" element={<ScanProgressPage />} />
      <Route path="/report/:scanId" element={<FreeReportPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  </BrowserRouter>
);
