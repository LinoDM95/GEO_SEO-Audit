export type ScanStatus = "pending" | "running" | "completed" | "partial" | "failed";

export type ScanPhase =
  | "queued"
  | "validating"
  | "robots"
  | "sitemap"
  | "crawling"
  | "analyzing"
  | "scoring"
  | "reporting"
  | "done";

export interface Scan {
  id: string;
  seed_url: string;
  scan_type: "free" | "full";
  status: ScanStatus;
  phase: ScanPhase;
  progress_percent: number;
  max_pages: number;
  pages_discovered: number;
  pages_crawled: number;
  pages_failed: number;
  started_at: string | null;
  finished_at: string | null;
  error_message: string;
  created_at: string;
  updated_at: string;
}

export interface ScanCreateInput {
  url: string;
  contact_email?: string;
}
