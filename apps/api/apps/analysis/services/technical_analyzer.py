from __future__ import annotations

from urllib.parse import urlparse

from apps.scans.models import CrawledPage, Scan, Severity, TechnicalFinding


def analyze_technical(scan: Scan, pages: list[CrawledPage]) -> None:
    """Emit TechnicalFinding rows for technical issues across the crawl."""

    if not pages:
        return

    https_pages = [p for p in pages if urlparse(p.url).scheme == "https"]
    if len(https_pages) < len(pages):
        TechnicalFinding.objects.create(
            scan=scan,
            category="security",
            severity=Severity.HIGH,
            title="Some pages are not served over HTTPS",
            description=(
                "Pages without HTTPS are penalized by search engines and look untrustworthy "
                "to visitors and AI crawlers."
            ),
            recommendation="Force HTTPS via redirect for all URLs and install a valid TLS certificate.",
            evidence={"http_pages": len(pages) - len(https_pages)},
        )

    for page in pages:
        if page.status_code and page.status_code >= 400:
            TechnicalFinding.objects.create(
                scan=scan, page=page,
                category="status",
                severity=Severity.HIGH if page.status_code >= 500 else Severity.MEDIUM,
                title=f"HTTP {page.status_code} on {page.url}",
                description="The page returned an error status. Visitors and crawlers won't see content here.",
                recommendation="Fix the broken page or redirect it to a working URL.",
                evidence={"status": page.status_code, "url": page.url},
            )

        if page.has_noindex:
            TechnicalFinding.objects.create(
                scan=scan, page=page,
                category="indexability",
                severity=Severity.MEDIUM,
                title="Page is marked noindex",
                description=f"{page.url} contains a robots meta tag with 'noindex'.",
                recommendation="Remove the noindex tag if this page should appear in search results.",
                evidence={"url": page.url},
            )

        if page.response_time_ms > 3000:
            TechnicalFinding.objects.create(
                scan=scan, page=page,
                category="performance",
                severity=Severity.LOW,
                title="Slow response time",
                description=(
                    f"{page.url} responded in {page.response_time_ms} ms. "
                    "Slow pages hurt rankings and user experience."
                ),
                recommendation="Investigate server response time, caching, and CDN usage.",
                evidence={"response_time_ms": page.response_time_ms, "url": page.url},
            )
