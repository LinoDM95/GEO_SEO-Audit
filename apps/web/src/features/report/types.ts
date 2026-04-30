export interface Finding {
  category: string;
  severity: "info" | "low" | "medium" | "high" | "critical";
  title: string;
  description: string;
  recommendation: string;
}

export interface AiAssessment {
  available: boolean;
  summary: string;
  geo_readiness_notes: string;
  strengths: string[];
  weaknesses: string[];
  model: string | null;
  provider: string | null;
  hint: string;
  llm_error: string | null;
}

export interface FreeReport {
  scan_id: string;
  status: string;
  domain: string;
  crawled_pages: number;
  failed_pages: number;
  scoring_version: string;

  overall_score: number;
  technical_score: number;
  seo_score: number;
  content_score: number;
  entity_score: number;
  geo_score: number;

  summary: string;
  strengths: string[];
  weaknesses: string[];

  ai_assessment: AiAssessment;

  top_findings: Finding[];
  locked_findings_count: number;
}

export interface FreeReportPending {
  scan_id: string;
  status: string;
  phase: string;
  progress_percent: number;
  ready: false;
  message: string;
}

export type FreeReportResponse = FreeReport | FreeReportPending;

export function isReportReady(payload: FreeReportResponse): payload is FreeReport {
  return (payload as FreeReportPending).ready !== false;
}
