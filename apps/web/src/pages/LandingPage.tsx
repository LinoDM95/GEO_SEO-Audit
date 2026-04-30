import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";

import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { useStartScan } from "@/features/scan/hooks/useStartScan";
import { ApiError } from "@/lib/apiClient";

interface FormValues {
  url: string;
  contact_email: string;
}

const FEATURES = [
  {
    title: "Technisch crawlbar?",
    body: "robots.txt, Sitemap, HTTPS, Statuscodes, Weiterleitungen, Geschwindigkeit.",
  },
  {
    title: "Für KI verständlich?",
    body: "Organization-/LocalBusiness-Schema, About, Kontakt, FAQ, klare Aussagen.",
  },
  {
    title: "Klassische SEO?",
    body: "Title, Meta Description, H1, Content-Tiefe, Duplikate.",
  },
];

export const LandingPage = () => {
  const navigate = useNavigate();
  const startScan = useStartScan();
  const { register, handleSubmit, formState } = useForm<FormValues>({
    defaultValues: { url: "", contact_email: "" },
  });

  const onSubmit = handleSubmit(async (values) => {
    try {
      const scan = await startScan.mutateAsync({
        url: values.url.trim(),
        contact_email: values.contact_email.trim() || undefined,
      });
      navigate(`/scan/${scan.id}`);
    } catch {
      // surface error below — startScan.error contains it
    }
  });

  const errorMessage =
    startScan.error instanceof ApiError
      ? startScan.error.message
      : startScan.error
      ? "Etwas ist schiefgelaufen. Bitte versuche es erneut."
      : null;

  return (
    <main className="mx-auto flex min-h-screen max-w-3xl flex-col px-6 py-16">
      <header className="mb-10">
        <p className="text-sm font-medium uppercase tracking-wider text-brand-500">
          GEO/SEO Audit
        </p>
        <h1 className="mt-2 text-4xl font-semibold leading-tight tracking-tight md:text-5xl">
          Sehen klassische und KI-Suchsysteme deine Website wirklich?
        </h1>
        <p className="mt-4 text-lg text-ink-500">
          Trage deine URL ein. Wir prüfen Crawlbarkeit, SEO-Basics, strukturierte Daten und
          ob KI-Suchsysteme dein Angebot eindeutig verstehen können — kostenlos und in
          unter zwei Minuten.
        </p>
      </header>

      <Card>
        <form className="flex flex-col gap-4" onSubmit={onSubmit} noValidate>
          <Input
            label="Website-URL"
            type="text"
            placeholder="https://deinefirma.de"
            autoComplete="url"
            {...register("url", { required: true })}
          />

          <Input
            label="E-Mail (optional, für den Vollreport)"
            type="email"
            placeholder="du@firma.de"
            autoComplete="email"
            {...register("contact_email")}
          />

          <Button type="submit" disabled={!formState.isValid || startScan.isPending}>
            {startScan.isPending ? "Scan wird gestartet…" : "Kostenlosen Check starten"}
          </Button>

          {errorMessage && (
            <p className="text-sm text-rose-600" role="alert">
              {errorMessage}
            </p>
          )}
        </form>
      </Card>

      <section className="mt-12 grid gap-4 md:grid-cols-3">
        {FEATURES.map((feature) => (
          <Card key={feature.title} variant="embedded" padding="sm">
            <h3 className="text-sm font-semibold text-ink-900">{feature.title}</h3>
            <p className="mt-1 text-sm text-ink-500">{feature.body}</p>
          </Card>
        ))}
      </section>

      <footer className="mt-16 text-center text-xs text-ink-500">
        Wir versprechen keine Rankings in ChatGPT, Gemini, Perplexity oder Google AI Overviews.
        Wir prüfen, ob deine Website die Voraussetzungen dafür erfüllt.
      </footer>
    </main>
  );
};
