from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from apps.scans.models import CrawledPage, Scan, Severity, TechnicalFinding

from ..models import AnalysisResult
from .geo_analyzer import GeoFindings


WEIGHTS = {
    "technical": 0.20,
    "seo": 0.20,
    "content": 0.20,
    "entity": 0.20,
    "geo": 0.20,
}


@dataclass
class ScoreBreakdown:
    technical: int
    seo: int
    content: int
    entity: int
    geo: int
    overall: int


def score_scan(
    scan: Scan,
    pages: list[CrawledPage],
    geo: GeoFindings,
    llm_insights: dict[str, Any] | None = None,
    llm_error: str | None = None,
) -> AnalysisResult:
    """Build all sub-scores from crawl + findings and persist an AnalysisResult.

    Each score is 0..100, derived from a small set of explainable signals.
    """
    successful = [p for p in pages if p.status_code and 200 <= p.status_code < 400]
    findings = list(scan.findings.all())
    severity_count = _count_severity(findings)

    technical = _technical_score(scan, pages, severity_count)
    seo = _seo_score(successful, severity_count)
    content = _content_score(successful)
    entity = _entity_score(geo)
    geo_score = _geo_score(geo, severity_count)

    overall = round(
        WEIGHTS["technical"] * technical
        + WEIGHTS["seo"] * seo
        + WEIGHTS["content"] * content
        + WEIGHTS["entity"] * entity
        + WEIGHTS["geo"] * geo_score
    )

    summary, strengths, weaknesses = _summarize(
        scan, successful, geo, ScoreBreakdown(technical, seo, content, entity, geo_score, overall)
    )

    recommendations = _recommendations(findings)

    raw_base: dict[str, Any] = {
        "weights": WEIGHTS,
        "severity_count": severity_count,
        "successful_pages": len(successful),
        "total_pages": len(pages),
        "schema_types_seen": sorted(geo.schema_types_seen),
    }
    if llm_insights:
        raw_base["llm"] = {k: v for k, v in llm_insights.items()}
    if llm_error:
        raw_base["llm_error"] = llm_error

    result, _ = AnalysisResult.objects.update_or_create(
        scan=scan,
        defaults={
            "scoring_version": AnalysisResult.SCORING_VERSION,
            "technical_score": technical,
            "seo_score": seo,
            "content_score": content,
            "entity_score": entity,
            "geo_score": geo_score,
            "overall_score": overall,
            "summary": summary,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "recommendations": recommendations,
            "raw_analysis": raw_base,
        },
    )
    return result


# ---- per-score helpers ---------------------------------------------------


def _technical_score(scan: Scan, pages: list[CrawledPage], severity_count: dict[str, int]) -> int:
    score = 100
    if not pages:
        return 0
    failed_ratio = scan.pages_failed / max(scan.pages_failed + scan.pages_crawled, 1)
    score -= int(failed_ratio * 40)
    score -= severity_count.get("critical", 0) * 25
    score -= severity_count.get("high", 0) * 8
    score -= severity_count.get("medium", 0) * 3
    return _clamp(score)


def _seo_score(successful: list[CrawledPage], severity_count: dict[str, int]) -> int:
    if not successful:
        return 0
    score = 100
    missing_title = sum(1 for p in successful if not p.title)
    missing_desc = sum(1 for p in successful if not p.meta_description)
    missing_h1 = sum(1 for p in successful if not p.h1)
    n = len(successful)
    score -= int((missing_title / n) * 30)
    score -= int((missing_desc / n) * 25)
    score -= int((missing_h1 / n) * 20)
    score -= severity_count.get("high", 0) * 4
    return _clamp(score)


def _content_score(successful: list[CrawledPage]) -> int:
    if not successful:
        return 0
    avg_words = sum(p.word_count for p in successful) / len(successful)
    if avg_words >= 600:
        base = 95
    elif avg_words >= 350:
        base = 80
    elif avg_words >= 200:
        base = 60
    elif avg_words >= 80:
        base = 40
    else:
        base = 20
    hashes = {p.content_hash for p in successful if p.content_hash}
    if successful and len(hashes) < len(successful):
        base -= 10
    return _clamp(base)


def _entity_score(geo: GeoFindings) -> int:
    score = 0
    if geo.has_organization_schema or geo.has_localbusiness_schema:
        score += 45
    if geo.has_about_page:
        score += 25
    if geo.has_contact_info:
        score += 20
    if "WebSite" in geo.schema_types_seen:
        score += 5
    if "BreadcrumbList" in geo.schema_types_seen:
        score += 5
    return _clamp(score)


def _geo_score(geo: GeoFindings, severity_count: dict[str, int]) -> int:
    score = 50
    if geo.has_faq:
        score += 20
    if geo.has_organization_schema or geo.has_localbusiness_schema:
        score += 15
    if geo.has_about_page:
        score += 10
    if geo.has_contact_info:
        score += 5
    score -= severity_count.get("critical", 0) * 10
    score -= severity_count.get("high", 0) * 3
    return _clamp(score)


# ---- summary & recommendations ------------------------------------------


def _summarize(
    scan: Scan, successful: list[CrawledPage], geo: GeoFindings, scores: ScoreBreakdown
) -> tuple[str, list[str], list[str]]:
    summary_parts = [
        f"We crawled {len(successful)} of {scan.pages_crawled + scan.pages_failed} discovered pages.",
        f"Overall readiness score: {scores.overall}/100.",
    ]
    if scores.overall >= 80:
        summary_parts.append("Strong baseline — focused improvements will move the needle.")
    elif scores.overall >= 55:
        summary_parts.append("Decent baseline with clear gaps. Several high-impact fixes are available.")
    else:
        summary_parts.append("Significant gaps detected. Addressing the top issues should yield quick wins.")

    strengths: list[str] = []
    if scores.technical >= 75:
        strengths.append("Site is technically reachable and crawlable.")
    if scores.seo >= 75:
        strengths.append("SEO basics (titles, descriptions, H1) are mostly in place.")
    if geo.has_organization_schema or geo.has_localbusiness_schema:
        strengths.append("Structured data identifies your business to search and AI systems.")
    if geo.has_about_page and geo.has_contact_info:
        strengths.append("About and contact information are present and discoverable.")

    weaknesses: list[str] = []
    if scores.entity < 60:
        weaknesses.append("Entity signals are weak — AI systems may not recognize who you are.")
    if scores.geo < 60:
        weaknesses.append("Site is not yet well-prepared for AI answer engines.")
    if scores.content < 60:
        weaknesses.append("Content depth is low on several pages.")
    if scores.seo < 60:
        weaknesses.append("Core SEO elements (titles, descriptions, H1) need work.")
    if scores.technical < 60:
        weaknesses.append("Technical issues are limiting crawlability.")

    return " ".join(summary_parts), strengths, weaknesses


def _recommendations(findings: list[TechnicalFinding]) -> list[dict]:
    severity_order = {
        Severity.CRITICAL: 0, Severity.HIGH: 1, Severity.MEDIUM: 2,
        Severity.LOW: 3, Severity.INFO: 4,
    }
    sorted_findings = sorted(findings, key=lambda f: severity_order.get(f.severity, 99))
    recs: list[dict] = []
    seen_titles: set[str] = set()
    for f in sorted_findings:
        if f.title in seen_titles:
            continue
        seen_titles.add(f.title)
        recs.append(
            {
                "priority": f.severity,
                "category": f.category,
                "title": f.title,
                "description": f.description,
                "recommendation": f.recommendation,
            }
        )
        if len(recs) >= 30:
            break
    return recs


def _count_severity(findings: list[TechnicalFinding]) -> dict[str, int]:
    counts = {s.value: 0 for s in Severity}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    return counts


def _clamp(value: int) -> int:
    if value < 0:
        return 0
    if value > 100:
        return 100
    return int(value)
