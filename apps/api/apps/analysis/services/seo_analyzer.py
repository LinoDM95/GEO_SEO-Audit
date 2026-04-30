from __future__ import annotations

from apps.scans.models import CrawledPage, Scan, Severity, TechnicalFinding


TITLE_MIN = 25
TITLE_MAX = 65
META_DESC_MIN = 60
META_DESC_MAX = 165
THIN_CONTENT_WORDS = 200


def analyze_seo(scan: Scan, pages: list[CrawledPage]) -> None:
    if not pages:
        return

    successful = [p for p in pages if p.status_code and 200 <= p.status_code < 400]

    for page in successful:
        if not page.title:
            TechnicalFinding.objects.create(
                scan=scan, page=page,
                category="seo_metadata",
                severity=Severity.HIGH,
                title="Missing <title>",
                description=f"{page.url} has no title tag. The title is one of the strongest SEO signals.",
                recommendation="Write a unique, descriptive title (about 50–60 characters).",
                evidence={"url": page.url},
            )
        else:
            length = len(page.title)
            if length < TITLE_MIN:
                TechnicalFinding.objects.create(
                    scan=scan, page=page,
                    category="seo_metadata", severity=Severity.LOW,
                    title="Short title",
                    description=f"Title on {page.url} is only {length} characters.",
                    recommendation="Expand the title to ~50–60 characters with relevant keywords and context.",
                    evidence={"length": length, "url": page.url},
                )
            elif length > TITLE_MAX:
                TechnicalFinding.objects.create(
                    scan=scan, page=page,
                    category="seo_metadata", severity=Severity.LOW,
                    title="Long title",
                    description=f"Title on {page.url} is {length} characters and may be truncated in SERPs.",
                    recommendation="Shorten the title to roughly 60 characters.",
                    evidence={"length": length, "url": page.url},
                )

        if not page.meta_description:
            TechnicalFinding.objects.create(
                scan=scan, page=page,
                category="seo_metadata", severity=Severity.MEDIUM,
                title="Missing meta description",
                description=f"{page.url} has no meta description.",
                recommendation="Write a 120–155 character meta description that summarizes the page.",
                evidence={"url": page.url},
            )
        else:
            length = len(page.meta_description)
            if length < META_DESC_MIN or length > META_DESC_MAX:
                TechnicalFinding.objects.create(
                    scan=scan, page=page,
                    category="seo_metadata", severity=Severity.LOW,
                    title="Meta description out of recommended range",
                    description=f"Meta description on {page.url} is {length} characters.",
                    recommendation="Aim for 120–155 characters.",
                    evidence={"length": length, "url": page.url},
                )

        if not page.h1:
            TechnicalFinding.objects.create(
                scan=scan, page=page,
                category="seo_structure", severity=Severity.MEDIUM,
                title="Missing H1",
                description=f"{page.url} has no <h1>.",
                recommendation="Add a single, descriptive H1 that clearly states the page topic.",
                evidence={"url": page.url},
            )

        if page.word_count and page.word_count < THIN_CONTENT_WORDS:
            TechnicalFinding.objects.create(
                scan=scan, page=page,
                category="content", severity=Severity.LOW,
                title="Thin content",
                description=(
                    f"{page.url} has only {page.word_count} words of visible text. "
                    "Pages with very little content tend to underperform."
                ),
                recommendation="Expand the content with information that actually helps visitors decide.",
                evidence={"word_count": page.word_count, "url": page.url},
            )

    titles = [p.title for p in successful if p.title]
    duplicate_titles = {t for t in titles if titles.count(t) > 1}
    if duplicate_titles:
        TechnicalFinding.objects.create(
            scan=scan,
            category="seo_metadata", severity=Severity.MEDIUM,
            title="Duplicate <title> across pages",
            description="Multiple pages share the same title, which makes them hard to distinguish in search results.",
            recommendation="Give each page a unique, descriptive title.",
            evidence={"duplicates": list(duplicate_titles)[:10]},
        )
