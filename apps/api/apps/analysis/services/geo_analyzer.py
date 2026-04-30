from __future__ import annotations

from dataclasses import dataclass, field

from apps.scans.models import CrawledPage, Scan, Severity, TechnicalFinding


@dataclass
class GeoFindings:
    has_organization_schema: bool = False
    has_localbusiness_schema: bool = False
    has_about_page: bool = False
    has_contact_info: bool = False
    has_faq: bool = False
    has_structured_lists: bool = False
    schema_types_seen: set[str] = field(default_factory=set)
    pages_count: int = 0


def analyze_geo(scan: Scan, pages: list[CrawledPage]) -> GeoFindings:
    """Heuristic GEO/AI-readiness analysis. Pure heuristics; no LLM needed for the MVP.

    Looks for entity clarity (Organization/LocalBusiness schema, About/Contact pages),
    answerability (FAQ patterns, structured content), and trust signals.
    """
    findings = GeoFindings(pages_count=len(pages))
    if not pages:
        return findings

    for page in pages:
        for t in page.schema_types or []:
            findings.schema_types_seen.add(t)
        if page.schema_types:
            if "Organization" in page.schema_types:
                findings.has_organization_schema = True
            if "LocalBusiness" in page.schema_types:
                findings.has_localbusiness_schema = True
            if "FAQPage" in page.schema_types:
                findings.has_faq = True

        url_lower = page.url.lower()
        text_lower = (page.extracted_text or "").lower()
        if any(k in url_lower for k in ("/about", "/ueber", "/über", "/about-us", "/team")):
            findings.has_about_page = True
        if any(k in text_lower for k in ("über uns", "about us", "wer wir sind")):
            findings.has_about_page = True
        if any(k in url_lower for k in ("/contact", "/kontakt", "/impressum")):
            findings.has_contact_info = True
        if any(k in text_lower for k in ("häufige fragen", "frequently asked", " faq")):
            findings.has_faq = True

    if not findings.has_organization_schema and not findings.has_localbusiness_schema:
        TechnicalFinding.objects.create(
            scan=scan,
            category="geo_entity",
            severity=Severity.HIGH,
            title="No Organization or LocalBusiness schema found",
            description=(
                "AI search engines and classic search engines rely on JSON-LD to understand "
                "who you are. Without Organization or LocalBusiness markup, your business "
                "is harder to identify and cite."
            ),
            recommendation=(
                "Add JSON-LD with @type Organization (or LocalBusiness for location-based "
                "businesses) including name, url, logo, address, contactPoint, and sameAs links."
            ),
            evidence={"schema_types_seen": sorted(findings.schema_types_seen)},
        )

    if not findings.has_about_page:
        TechnicalFinding.objects.create(
            scan=scan,
            category="geo_entity",
            severity=Severity.MEDIUM,
            title="No clear About / company description found",
            description=(
                "We could not find a recognizable About page. AI systems struggle to summarize "
                "a business that does not describe itself clearly in one place."
            ),
            recommendation=(
                "Create an About page that states what you do, for whom, and where, in plain "
                "language. Keep it factual; avoid pure marketing copy."
            ),
            evidence={},
        )

    if not findings.has_contact_info:
        TechnicalFinding.objects.create(
            scan=scan,
            category="trust",
            severity=Severity.MEDIUM,
            title="No contact / imprint information detected",
            description=(
                "Contact and imprint information is a strong trust signal for both users and "
                "AI systems."
            ),
            recommendation=(
                "Add a /kontakt or /contact page with phone, email and (where applicable) address. "
                "Include an imprint/legal page where required."
            ),
            evidence={},
        )

    if not findings.has_faq:
        TechnicalFinding.objects.create(
            scan=scan,
            category="geo_answerability",
            severity=Severity.LOW,
            title="No FAQ-style content detected",
            description=(
                "FAQs are the format AI answer engines quote most often because they map "
                "1:1 to questions users ask."
            ),
            recommendation=(
                "Add an FAQ section addressing the 5–10 questions your customers ask before "
                "buying. Mark it up with FAQPage JSON-LD."
            ),
            evidence={},
        )

    return findings
