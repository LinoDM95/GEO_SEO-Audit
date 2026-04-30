import logging
from collections import deque

from django.conf import settings
from django.utils import timezone

from apps.analysis.services.geo_analyzer import analyze_geo
from apps.analysis.services.llm_analyzer import enrich_analysis_with_llm
from apps.analysis.services.scoring import score_scan
from apps.analysis.services.seo_analyzer import analyze_seo
from apps.analysis.services.technical_analyzer import analyze_technical
from apps.crawler.services.fetcher import fetch_html
from apps.crawler.services.link_extractor import extract_internal_links
from apps.crawler.services.parser import parse_page
from apps.crawler.services.robots import RobotsPolicy, load_robots
from apps.crawler.services.sitemap import discover_sitemap_urls
from apps.crawler.services.url_utils import (
    UrlValidationError,
    normalize_url,
    same_registered_domain,
)
from apps.reports.services.report_builder import build_free_report

from ..models import (
    CrawledPage,
    Scan,
    ScanPhase,
    ScanStatus,
    Severity,
    TechnicalFinding,
)

logger = logging.getLogger(__name__)


class Progress:
    """Progress percentages per scan phase. Centralised so UI/copy stays in sync."""

    VALIDATING = 5
    ROBOTS = 12
    SITEMAP = 20
    CRAWLING_START = 30
    CRAWLING_MAX = 80
    ANALYZING = 85
    SCORING = 92
    REPORTING = 96
    DONE = 100


# How many pages to keep in the BFS frontier relative to max_pages.
SEED_OVERSAMPLE = 3
QUEUE_OVERSAMPLE = 4

# Truncation limits for fields persisted on CrawledPage.
TITLE_MAX = 1024
META_DESC_MAX = 2000
H1_MAX = 1024
CANONICAL_MAX = 2048
EXTRACTED_TEXT_MAX = 20000
ERROR_MESSAGE_MAX = 1000

AI_BOTS = ("GPTBot", "ClaudeBot", "PerplexityBot", "OAI-SearchBot")


class ScanOrchestrator:
    """Coordinates the full scan: validate -> robots -> sitemap -> crawl -> analyze -> score -> report.

    The orchestrator is intentionally thin: each step delegates to a service.
    """

    def __init__(self, scan_id: str):
        self.scan_id = scan_id

    def run(self) -> dict:
        scan = Scan.objects.select_related("project").get(id=self.scan_id)
        try:
            self._mark_running(scan)
            self._validate(scan)
            policy = self._load_robots(scan)
            seed_urls = self._discover(scan, policy)
            self._crawl(scan, policy, seed_urls)
            self._analyze_and_score(scan)
            self._build_report(scan)
            self._finalize(scan)
            return {"status": scan.status, "scan_id": str(scan.id)}
        except Exception as exc:  # noqa: BLE001
            logger.exception("Scan failed scan_id=%s", scan.id)
            scan.status = ScanStatus.FAILED
            scan.phase = ScanPhase.DONE
            scan.error_message = str(exc)[:ERROR_MESSAGE_MAX]
            scan.finished_at = timezone.now()
            scan.progress_percent = Progress.DONE
            scan.save(
                update_fields=[
                    "status", "phase", "error_message", "finished_at",
                    "progress_percent", "updated_at",
                ]
            )
            return {"status": "failed", "scan_id": str(scan.id), "error": str(exc)}

    # ---- phases ---------------------------------------------------------

    def _set_phase(self, scan: Scan, phase: str, progress: int) -> None:
        scan.phase = phase
        scan.progress_percent = progress
        scan.save(update_fields=["phase", "progress_percent", "updated_at"])

    def _mark_running(self, scan: Scan) -> None:
        scan.status = ScanStatus.RUNNING
        scan.phase = ScanPhase.VALIDATING
        scan.progress_percent = Progress.VALIDATING
        scan.started_at = timezone.now()
        scan.save(
            update_fields=[
                "status", "phase", "progress_percent", "started_at", "updated_at",
            ]
        )

    def _validate(self, scan: Scan) -> None:
        try:
            scan.seed_url = normalize_url(scan.seed_url)
        except UrlValidationError as exc:
            raise RuntimeError(f"URL validation failed: {exc}") from exc
        scan.save(update_fields=["seed_url", "updated_at"])

    def _load_robots(self, scan: Scan) -> RobotsPolicy:
        self._set_phase(scan, ScanPhase.ROBOTS, Progress.ROBOTS)
        policy = load_robots(scan.seed_url, user_agent=settings.CRAWLER_USER_AGENT)
        if not policy.can_fetch(scan.seed_url):
            TechnicalFinding.objects.create(
                scan=scan,
                category="crawlability",
                severity=Severity.HIGH,
                title="robots.txt blocks the entry URL",
                description=(
                    "The submitted URL is disallowed for our user agent in robots.txt. "
                    "We will still report on what we can see (status, redirects, robots/sitemap)."
                ),
                recommendation=(
                    "Review robots.txt rules. Ensure that public pages are not blocked from "
                    "search engines and AI crawlers (Googlebot, Bingbot, GPTBot, ClaudeBot)."
                ),
                evidence={"robots_url": policy.robots_url},
            )
        for ai_bot in AI_BOTS:
            if policy.is_user_agent_disallowed(ai_bot, scan.seed_url):
                TechnicalFinding.objects.create(
                    scan=scan,
                    category="ai_crawlability",
                    severity=Severity.MEDIUM,
                    title=f"{ai_bot} appears to be blocked by robots.txt",
                    description=(
                        f"robots.txt contains a Disallow rule that affects {ai_bot}. "
                        "AI search systems may be unable to crawl this site."
                    ),
                    recommendation=(
                        "If you want to be visible in AI answer engines, remove the Disallow "
                        f"for {ai_bot} or add an explicit Allow rule."
                    ),
                    evidence={"robots_url": policy.robots_url, "user_agent": ai_bot},
                )
        return policy

    def _discover(self, scan: Scan, policy: RobotsPolicy) -> list[str]:
        self._set_phase(scan, ScanPhase.SITEMAP, Progress.SITEMAP)

        seeds: list[str] = [scan.seed_url]
        sitemap_urls = discover_sitemap_urls(scan.seed_url, policy.sitemap_urls)
        seed_cap = scan.max_pages * SEED_OVERSAMPLE
        for u in sitemap_urls:
            if same_registered_domain(u, scan.seed_url) and u not in seeds:
                seeds.append(u)
            if len(seeds) >= seed_cap:
                break

        scan.pages_discovered = len(seeds)
        scan.save(update_fields=["pages_discovered", "updated_at"])
        return seeds

    def _crawl(self, scan: Scan, policy: RobotsPolicy, seeds: list[str]) -> None:
        self._set_phase(scan, ScanPhase.CRAWLING, Progress.CRAWLING_START)

        seen: set[str] = set()
        queue: deque[str] = deque(seeds)
        crawled = 0
        failed = 0
        queue_cap = scan.max_pages * QUEUE_OVERSAMPLE
        progress_span = Progress.CRAWLING_MAX - Progress.CRAWLING_START

        while queue and crawled < scan.max_pages:
            url = queue.popleft()
            if url in seen:
                continue
            seen.add(url)

            if not policy.can_fetch(url):
                TechnicalFinding.objects.create(
                    scan=scan,
                    category="crawlability",
                    severity=Severity.LOW,
                    title="Page disallowed by robots.txt",
                    description=f"The URL {url} is disallowed in robots.txt.",
                    recommendation="Review whether this page should be crawlable.",
                    evidence={"url": url},
                )
                continue

            result = fetch_html(url)
            if not result.ok:
                failed += 1
                CrawledPage.objects.create(
                    scan=scan,
                    url=url,
                    status_code=result.status_code or 0,
                    error=result.error or "fetch_failed",
                    response_time_ms=result.response_time_ms,
                )
                continue

            parsed = parse_page(result.final_url or url, result.html)
            page = CrawledPage.objects.create(
                scan=scan,
                url=url,
                final_url=result.final_url or "",
                status_code=result.status_code or 0,
                response_time_ms=result.response_time_ms,
                title=parsed.title[:TITLE_MAX],
                meta_description=parsed.meta_description[:META_DESC_MAX],
                h1=parsed.h1[:H1_MAX],
                canonical_url=parsed.canonical_url[:CANONICAL_MAX],
                has_noindex=parsed.has_noindex,
                has_nofollow=parsed.has_nofollow,
                schema_types=parsed.schema_types,
                extracted_text=parsed.text[:EXTRACTED_TEXT_MAX],
                word_count=parsed.word_count,
                internal_links_count=0,
                external_links_count=0,
                content_hash=parsed.content_hash,
            )

            internal_links, external_links = extract_internal_links(
                result.final_url or url, parsed.links, scan.seed_url
            )
            page.internal_links_count = len(internal_links)
            page.external_links_count = len(external_links)
            page.save(update_fields=["internal_links_count", "external_links_count"])

            crawled += 1
            for link in internal_links:
                if link not in seen and len(seen) + len(queue) < queue_cap:
                    queue.append(link)

            scan.pages_crawled = crawled
            scan.pages_failed = failed
            progress = Progress.CRAWLING_START + int(
                progress_span * crawled / max(scan.max_pages, 1)
            )
            scan.progress_percent = min(progress, Progress.CRAWLING_MAX)
            scan.save(
                update_fields=[
                    "pages_crawled", "pages_failed", "progress_percent", "updated_at",
                ]
            )

        if crawled == 0:
            raise RuntimeError(
                "No pages could be crawled. The site may block our crawler or be unreachable."
            )

    def _analyze_and_score(self, scan: Scan) -> None:
        self._set_phase(scan, ScanPhase.ANALYZING, Progress.ANALYZING)

        pages = list(scan.pages.all())

        analyze_technical(scan, pages)
        analyze_seo(scan, pages)
        geo_findings = analyze_geo(scan, pages)
        llm_insights, llm_error = enrich_analysis_with_llm(scan, pages, geo_findings)

        self._set_phase(scan, ScanPhase.SCORING, Progress.SCORING)
        score_scan(scan, pages, geo=geo_findings, llm_insights=llm_insights, llm_error=llm_error)

    def _build_report(self, scan: Scan) -> None:
        self._set_phase(scan, ScanPhase.REPORTING, Progress.REPORTING)
        build_free_report(scan)

    def _finalize(self, scan: Scan) -> None:
        if scan.pages_failed and scan.pages_failed >= scan.pages_crawled:
            scan.status = ScanStatus.PARTIAL
        else:
            scan.status = ScanStatus.COMPLETED
        scan.phase = ScanPhase.DONE
        scan.progress_percent = Progress.DONE
        scan.finished_at = timezone.now()
        scan.save(
            update_fields=[
                "status", "phase", "progress_percent", "finished_at", "updated_at",
            ]
        )
