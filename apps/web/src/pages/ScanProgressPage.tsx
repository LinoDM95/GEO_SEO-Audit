import { useEffect } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { Card } from "@/components/ui/Card";
import { useScanStatus } from "@/features/scan/hooks/useScanStatus";
import { PHASE_LABEL } from "@/features/scan/phaseLabels";

interface StatProps {
  label: string;
  value: number;
}

const Stat = ({ label, value }: StatProps) => (
  <div className="rounded-lg bg-slate-50 px-3 py-3 ring-1 ring-inset ring-slate-900/5">
    <dt className="text-xs uppercase tracking-wide text-ink-500">{label}</dt>
    <dd className="mt-1 text-xl font-semibold tabular-nums text-ink-900">{value}</dd>
  </div>
);

export const ScanProgressPage = () => {
  const { scanId } = useParams<{ scanId: string }>();
  const navigate = useNavigate();
  const { data, error } = useScanStatus(scanId);

  useEffect(() => {
    if (data && (data.status === "completed" || data.status === "partial")) {
      navigate(`/report/${data.id}`, { replace: true });
    }
  }, [data, navigate]);

  return (
    <main className="mx-auto flex min-h-screen max-w-2xl flex-col px-6 py-16">
      <h1 className="text-2xl font-semibold tracking-tight text-ink-900">
        Wir scannen deine Website
      </h1>
      <p className="mt-2 text-ink-500">
        Das dauert in der Regel unter zwei Minuten. Du kannst das Fenster offen lassen.
      </p>

      <Card className="mt-8">
        {error && (
          <p className="text-sm text-rose-600" role="alert">
            Status konnte nicht geladen werden. Bitte lade die Seite neu.
          </p>
        )}

        {!data && !error && <p className="text-ink-500">Lade Scan…</p>}

        {data && (
          <div className="flex flex-col gap-5">
            <div>
              <p className="text-sm text-ink-500">URL</p>
              <p className="break-all font-medium text-ink-900">{data.seed_url}</p>
            </div>

            <div>
              <div className="mb-2 flex items-center justify-between text-sm">
                <span className="font-medium text-ink-900">{PHASE_LABEL[data.phase]}</span>
                <span className="tabular-nums text-ink-500">{data.progress_percent}%</span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-slate-200">
                <div
                  className="h-full rounded-full bg-brand-500 transition-all duration-300"
                  style={{ width: `${data.progress_percent}%` }}
                />
              </div>
            </div>

            <dl className="grid grid-cols-3 gap-3 text-sm">
              <Stat label="Entdeckt" value={data.pages_discovered} />
              <Stat label="Gecrawlt" value={data.pages_crawled} />
              <Stat label="Fehlgeschlagen" value={data.pages_failed} />
            </dl>

            {data.status === "failed" && (
              <p className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700" role="alert">
                Scan fehlgeschlagen: {data.error_message || "Unbekannter Fehler"}
              </p>
            )}
          </div>
        )}
      </Card>
    </main>
  );
};
