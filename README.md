# GEO/SEO Audit

Monorepo: Django/DRF backend + Vite/React frontend. Scannt eine User-URL,
crawlt sie, prüft technisches SEO, klassisches SEO und „Generative Engine
Optimization" (KI-Suchsysteme), und liefert einen kostenlosen Score-Report.

> **Solo-Modus:** Standardmäßig läuft das Projekt **ohne externe Dienste** —
> SQLite als DB, Celery synchron (kein Redis nötig). Optional kann später
> auf PostgreSQL + Redis umgeschaltet werden.

## Stack

| Bereich | Tech |
|---------|------|
| Backend | Python 3.10+, Django 5, DRF, Celery |
| Frontend | Vite 5, React 18, TypeScript, Tailwind 3, TanStack Query |
| DB (Default) | SQLite |
| DB (Production) | PostgreSQL (optional, per ENV) |
| Async (Default) | Celery EAGER (synchron) |
| Async (Production) | Celery + Redis (optional, per ENV) |
| LLM (optional) | Google Gemini |

## Projektstruktur

```
apps/
  api/                       Django + DRF + Celery
    config/                  Settings, URLs, Celery
    apps/
      core/                  Cross-cutting (TimeStampedModel, HTTP-Helpers)
      projects/              Project (eine Domain)
      scans/                 Scan, CrawledPage, TechnicalFinding, Orchestrator
      crawler/               robots, sitemap, fetcher, parser, url_utils (SSRF)
      analysis/              technical/seo/geo/llm-Analyzer + Scoring
      reports/               Report-Builder, Free-View Serializer
  web/                       Vite + React + TypeScript SPA
    src/
      app/                   Providers, Router
      components/ui/         Primitives (Button, Card, Input)
      components/feedback/   Visualisierungen (ScoreCircle)
      features/scan/         API/Hooks/Typen für /api/scans/*
      features/report/       API/Hooks/Typen für /api/reports/*
      lib/                   apiClient, env, cn
      pages/                 Route-Komponenten
      styles/                index.css
.cursor/rules/               Projekt-Konventionen für AI-Coding-Agents
```

## Voraussetzungen

- **Python 3.10+** und `pip`
- **Node.js 18+** und `npm`

Das ist alles. Keine externe Datenbank, kein Redis, kein Docker erforderlich
für das lokale Solo-Setup.

## Quickstart (Solo-Modus)

```bash
# 1. Repository klonen
git clone https://github.com/LinoDM95/GEO_SEO-Audit.git
cd GEO_SEO-Audit

# 2. Environment-Datei
cp .env.example .env
# .env öffnen und mindestens DJANGO_SECRET_KEY setzen.
# Optional: LLM_API_KEY für KI-Einschätzung.

# 3. Backend starten
cd apps/api
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
# Backend läuft auf http://localhost:8000

# 4. Frontend starten (in einem zweiten Terminal)
cd apps/web
npm install
npm run dev
# Frontend läuft auf http://localhost:5173
```

App im Browser öffnen: **http://localhost:5173**

## Endpoints

| Method | Path | Zweck |
|--------|------|-------|
| GET | `/api/health/` | Liveness-Probe |
| POST | `/api/scans/` | Neuen Scan starten (Body: `{ "url": "..." }`) |
| GET | `/api/scans/{id}/` | Scan-Status + Fortschritt |
| GET | `/api/reports/{scan_id}/free/` | Kostenloser Score-Report |

## MVP-Scope (Phase 1 — implementiert)

- POST `/api/scans/` akzeptiert URL, validiert (SSRF-Schutz), startet Crawl-Task
- Crawler: `robots.txt`, `sitemap.xml`, BFS über interne Links bis `CRAWLER_FREE_MAX_PAGES`
- Analyse: technisch + SEO + GEO + optional LLM (Gemini)
- Scoring (versioniert) → kostenloser Report
- Frontend: Landing → Progress (Polling) → Free-Report

**Bewusst out of scope für MVP:**
User-Auth, Organizations, Stripe/Payments, PDF-Export, Playwright JS-Rendering,
KI-Prompt-Tests, Monitoring, White-Label.

## Production-Setup (optional)

Statt Solo-Modus mit echter Datenbank + Worker:

1. `DJANGO_SETTINGS_MODULE=config.settings.production` setzen
2. PostgreSQL: `POSTGRES_HOST`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` setzen
3. Redis: `CELERY_BROKER_URL=redis://...`, `CELERY_EAGER=false` setzen
4. Worker separat starten: `celery -A config worker -l info --concurrency=2`
5. WSGI-Server statt `runserver`: `gunicorn config.wsgi:application`

## Tests

```bash
# Backend
cd apps/api
pytest

# Frontend (sobald Vitest eingerichtet)
cd apps/web
npm run test
```

## Konventionen für AI-Coding-Agents

Dieses Repository nutzt Cursor-Rules unter `.cursor/rules/`:

- **`project-conventions.mdc`** — Architektur, DRY-Pflicht, Workflow
- **`frontend-patterns.mdc`** — React/TS/Tailwind-Patterns
- **`backend-patterns.mdc`** — Django/DRF/Celery-Patterns
- **`design-system.mdc`** — Calm-Premium-UI-Tokens
- **`security-standards.mdc`** — OWASP Top 10 + SSRF-Schutz für den Crawler
- **`scalability-performance.mdc`** — Skalierungs-Checkliste

Beim Erweitern: zuerst Rules lesen, dann Code anfassen.

## Sicherheitshinweise

- **`.env`** niemals committen (steht in `.gitignore`).
- **SSRF-Schutz** für gecrawlte URLs ist in `apps/api/apps/crawler/services/url_utils.py` zentralisiert. Nicht umgehen.
- **`LLM_API_KEY`** wird beim Logging redacted, nicht aus der `.env` herauskopieren.

## Lizenz

Privat — alle Rechte vorbehalten.
