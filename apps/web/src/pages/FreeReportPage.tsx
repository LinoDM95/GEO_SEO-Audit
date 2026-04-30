import { Link, useParams } from "react-router-dom";

import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ScoreCircle } from "@/components/feedback/ScoreCircle";
import { useFreeReport } from "@/features/report/hooks/useFreeReport";
import { SEVERITY_LABEL, SEVERITY_STYLE } from "@/features/report/severity";
import { isReportReady } from "@/features/report/types";

export const FreeReportPage = () => {
  const { scanId } = useParams<{ scanId: string }>();
  const { data, error, isLoading } = useFreeReport(scanId);

  if (isLoading || !data) {
    return (
      <main className="mx-auto max-w-3xl px-6 py-16">
        <p className="text-ink-500">Report wird geladen…</p>
      </main>
    );
  }

  if (error) {
    return (
      <main className="mx-auto max-w-3xl px-6 py-16">
        <p className="text-rose-600" role="alert">
          Report konnte nicht geladen werden.
        </p>
        <Link to="/" className="mt-4 inline-block text-brand-500 underline">
          Zurück zur Startseite
        </Link>
      </main>
    );
  }

  if (!isReportReady(data)) {
    return (
      <main className="mx-auto max-w-3xl px-6 py-16">
        <p className="text-ink-500">{data.message}</p>
        <p className="mt-2 text-sm text-ink-500">
          Phase: {data.phase} · {data.progress_percent}%
        </p>
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-4xl px-6 py-16">
      <header className="mb-10">
        <p className="text-sm text-ink-500">Domain</p>
        <h1 className="mt-1 text-3xl font-semibold tracking-tight text-ink-900">
          {data.domain}
        </h1>
        <p className="mt-1 text-sm text-ink-500">
          {data.crawled_pages} Seiten ausgewertet
          {data.failed_pages > 0 ? `, ${data.failed_pages} fehlgeschlagen` : ""} · Scoring v
          {data.scoring_version}
        </p>
      </header>

      <Card>
        <div className="flex flex-col items-center gap-8 md:flex-row md:items-start">
          <ScoreCircle value={data.overall_score} label="Gesamtscore" size={160} />
          <div className="flex-1">
            <h2 className="text-xl font-semibold text-ink-900">Zusammenfassung</h2>
            <p className="mt-2 text-ink-700">{data.summary}</p>
          </div>
        </div>

        <div className="mt-8 grid grid-cols-2 gap-4 md:grid-cols-5">
          <ScoreCircle value={data.technical_score} label="Technisch" />
          <ScoreCircle value={data.seo_score} label="SEO" />
          <ScoreCircle value={data.content_score} label="Content" />
          <ScoreCircle value={data.entity_score} label="Entity" />
          <ScoreCircle value={data.geo_score} label="GEO" />
        </div>
      </Card>

      <Card variant="accent" className="mt-8">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <h2 className="text-xl font-semibold text-ink-900">KI-Einschätzung</h2>
            <p className="mt-1 text-sm text-ink-500">
              Zusätzliche Einordnung per Sprachmodell (GEO / Sichtbarkeit in KI-Antworten) — getrennt
              von den regelbasierten Scores.
            </p>
          </div>
          {data.ai_assessment.available && data.ai_assessment.model ? (
            <p className="shrink-0 text-xs text-ink-500">
              {data.ai_assessment.provider === "gemini" ? "Gemini" : data.ai_assessment.provider}
              <span className="text-ink-300"> · </span>
              {data.ai_assessment.model}
            </p>
          ) : null}
        </div>

        {!data.ai_assessment.available ? (
          <div className="mt-4 space-y-2 rounded-lg bg-slate-50 px-4 py-3 text-sm text-ink-600 ring-1 ring-inset ring-slate-900/5">
            <p>{data.ai_assessment.hint || "Keine KI-Einschätzung für diesen Scan."}</p>
            {data.ai_assessment.llm_error ? (
              <p className="font-mono text-xs text-rose-600/90">{data.ai_assessment.llm_error}</p>
            ) : null}
          </div>
        ) : (
          <div className="mt-6 space-y-6">
            {data.ai_assessment.summary ? (
              <div>
                <h3 className="text-sm font-semibold uppercase tracking-wide text-ink-500">
                  Gesamteinordnung
                </h3>
                <p className="mt-2 whitespace-pre-line text-sm leading-relaxed text-ink-700">
                  {data.ai_assessment.summary}
                </p>
              </div>
            ) : null}
            {data.ai_assessment.geo_readiness_notes ? (
              <div>
                <h3 className="text-sm font-semibold uppercase tracking-wide text-ink-500">
                  GEO / KI-Suche
                </h3>
                <p className="mt-2 whitespace-pre-line text-sm leading-relaxed text-ink-700">
                  {data.ai_assessment.geo_readiness_notes}
                </p>
              </div>
            ) : null}
            <div className="grid gap-6 md:grid-cols-2">
              <div>
                <h3 className="text-sm font-semibold text-ink-900">Stärken (KI)</h3>
                <ul className="mt-3 space-y-2 text-sm">
                  {data.ai_assessment.strengths.length > 0 ? (
                    data.ai_assessment.strengths.map((item, idx) => (
                      <li
                        key={idx}
                        className="rounded-lg bg-emerald-50 p-3 text-emerald-900 ring-1 ring-inset ring-emerald-500/15"
                      >
                        {item}
                      </li>
                    ))
                  ) : (
                    <li className="text-ink-500">Keine separaten KI-Stärken formuliert.</li>
                  )}
                </ul>
              </div>
              <div>
                <h3 className="text-sm font-semibold text-ink-900">Schwächen / Lücken (KI)</h3>
                <ul className="mt-3 space-y-2 text-sm">
                  {data.ai_assessment.weaknesses.length > 0 ? (
                    data.ai_assessment.weaknesses.map((item, idx) => (
                      <li
                        key={idx}
                        className="rounded-lg bg-rose-50 p-3 text-rose-900 ring-1 ring-inset ring-rose-500/15"
                      >
                        {item}
                      </li>
                    ))
                  ) : (
                    <li className="text-ink-500">Keine separaten KI-Schwächen formuliert.</li>
                  )}
                </ul>
              </div>
            </div>
          </div>
        )}
      </Card>

      <div className="mt-8 grid gap-6 md:grid-cols-2">
        <Card>
          <h3 className="text-lg font-semibold text-ink-900">Stärken</h3>
          <ul className="mt-3 space-y-2 text-sm">
            {data.strengths.length > 0 ? (
              data.strengths.map((item, idx) => (
                <li key={idx} className="rounded-lg bg-emerald-50 p-3 text-emerald-900">
                  {item}
                </li>
              ))
            ) : (
              <li className="text-ink-500">Noch keine deutlichen Stärken erkannt.</li>
            )}
          </ul>
        </Card>

        <Card>
          <h3 className="text-lg font-semibold text-ink-900">Schwächen</h3>
          <ul className="mt-3 space-y-2 text-sm">
            {data.weaknesses.length > 0 ? (
              data.weaknesses.map((item, idx) => (
                <li key={idx} className="rounded-lg bg-rose-50 p-3 text-rose-900">
                  {item}
                </li>
              ))
            ) : (
              <li className="text-ink-500">Keine kritischen Schwächen erkannt.</li>
            )}
          </ul>
        </Card>
      </div>

      <Card className="mt-8">
        <h3 className="text-lg font-semibold text-ink-900">Wichtigste Probleme</h3>
        <ul className="mt-4 space-y-4">
          {data.top_findings.map((finding, idx) => (
            <li
              key={idx}
              className="rounded-xl bg-slate-50/60 p-4 ring-1 ring-inset ring-slate-900/5"
            >
              <div className="flex items-center gap-2">
                <span
                  className={`rounded-full px-2 py-0.5 text-xs font-medium ${SEVERITY_STYLE[finding.severity]}`}
                >
                  {SEVERITY_LABEL[finding.severity]}
                </span>
                <span className="text-xs uppercase tracking-wide text-ink-500">
                  {finding.category}
                </span>
              </div>
              <h4 className="mt-2 font-semibold text-ink-900">{finding.title}</h4>
              <p className="mt-1 text-sm text-ink-700">{finding.description}</p>
              <p className="mt-2 text-sm text-ink-900">
                <span className="font-medium">Empfehlung: </span>
                {finding.recommendation}
              </p>
            </li>
          ))}
        </ul>

        {data.locked_findings_count > 0 && (
          <div className="mt-6 rounded-xl bg-brand-500/5 p-5 text-center ring-1 ring-inset ring-brand-500/20">
            <p className="text-sm font-medium text-brand-600">
              + {data.locked_findings_count} weitere Probleme im Vollreport
            </p>
            <p className="mt-1 text-sm text-ink-500">
              Konkrete Schritte, Textvorschläge, JSON-LD-Snippets und priorisierte To-dos.
            </p>
            <Button className="mt-4" variant="outline" disabled>
              Vollreport freischalten (bald verfügbar)
            </Button>
          </div>
        )}
      </Card>

      <p className="mt-10 text-center text-xs text-ink-500">
        Hinweis: Dieser Score bewertet, wie gut deine Website nach unseren Kriterien für klassische
        Suche und KI-Suchsysteme vorbereitet ist. Wir versprechen keine Rankings.
      </p>
    </main>
  );
};
