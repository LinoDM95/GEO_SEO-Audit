import type { ScanPhase } from "./types";

export const PHASE_LABEL: Record<ScanPhase, string> = {
  queued: "In Warteschlange",
  validating: "URL prüfen",
  robots: "robots.txt lesen",
  sitemap: "Sitemap analysieren",
  crawling: "Seiten abrufen",
  analyzing: "Inhalte auswerten",
  scoring: "Score berechnen",
  reporting: "Report aufbauen",
  done: "Fertig",
};
